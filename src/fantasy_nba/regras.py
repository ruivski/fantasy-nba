"""Regras da liga: interpretar a resposta da ESPN e comparar com o esperado. Sem rede."""

from collections.abc import Mapping
from dataclasses import dataclass
from decimal import Decimal

from fantasy_nba.campos import (
    ler_booleano,
    ler_decimal,
    ler_inteiro,
    ler_lista,
    ler_objeto,
    ler_texto,
)
from fantasy_nba.erros import ErroResposta

# Identificadores numéricos da ESPN, tirados da biblioteca espn-api.
ESTATISTICAS = {
    0: "PTS",
    1: "BLK",
    2: "STL",
    3: "AST",
    4: "OREB",
    5: "DREB",
    7: "EJ",
    8: "FF",
    9: "PF",
    10: "TF",
    11: "TO",
    12: "DQ",
    17: "3PM",
    23: "FGMI",
    24: "FTMI",
    25: "3PMI",
    37: "DD",
    38: "TD",
    39: "QD",
    43: "TW",
}
LUGARES = {
    0: "PG",
    1: "SG",
    2: "SF",
    3: "PF",
    4: "C",
    5: "G",
    6: "F",
    11: "UTIL",
    12: "BE",
    13: "IR",
}
JOGOS_FEITOS = 42
TODOS_OS_LUGARES = "15"
POSICAO_POSTE = "5"
DIAS_POR_SEMANA = 7


@dataclass(frozen=True)
class Regras:
    equipas: int
    formato: str
    pontos: Mapping[str, Decimal]
    lugares: Mapping[str, int]
    maximo_postes: int
    jogos_por_semana: int
    contratacoes_por_semana: int
    lista_intocaveis: bool


# Copiadas à mão da página de definições da liga em 2026-12-28.
REGRAS_ESPERADAS = Regras(
    equipas=6,
    formato="H2H_POINTS",
    pontos={
        "PTS": Decimal("1"),
        "3PM": Decimal("1"),
        "OREB": Decimal("1.5"),
        "DREB": Decimal("1"),
        "AST": Decimal("1.75"),
        "STL": Decimal("2"),
        "BLK": Decimal("2"),
        "DD": Decimal("2"),
        "TD": Decimal("5"),
        "QD": Decimal("10"),
        "TW": Decimal("3"),
        "FGMI": Decimal("-0.3"),
        "3PMI": Decimal("-0.75"),
        "FTMI": Decimal("-0.25"),
        "TO": Decimal("-0.5"),
        "PF": Decimal("-0.25"),
        "TF": Decimal("-1"),
        "FF": Decimal("-1"),
        "EJ": Decimal("-1"),
        "DQ": Decimal("-1"),
    },
    lugares={
        "PG": 1,
        "SG": 1,
        "SF": 1,
        "PF": 1,
        "C": 1,
        "G": 1,
        "F": 1,
        "UTIL": 3,
        "BE": 3,
        "IR": 1,
    },
    maximo_postes=4,
    jogos_por_semana=34,
    contratacoes_por_semana=7,
    lista_intocaveis=True,
)


def interpretar_regras(resposta: object) -> Regras:
    """Converte a vista `mSettings` da ESPN nas regras que usamos."""
    return Regras(
        equipas=ler_inteiro(resposta, "settings", "size"),
        formato=ler_texto(resposta, "settings", "scoringSettings", "scoringType"),
        pontos=_ler_pontos(ler_lista(resposta, "settings", "scoringSettings", "scoringItems")),
        lugares=_ler_lugares(
            ler_objeto(resposta, "settings", "rosterSettings", "lineupSlotCounts")
        ),
        maximo_postes=ler_inteiro(
            resposta, "settings", "rosterSettings", "positionLimits", POSICAO_POSTE
        ),
        jogos_por_semana=_ler_limite_de_jogos(
            ler_objeto(resposta, "settings", "rosterSettings", "lineupSlotStatLimits")
        ),
        contratacoes_por_semana=_ler_contratacoes(
            ler_objeto(resposta, "settings", "acquisitionSettings")
        ),
        lista_intocaveis=ler_booleano(
            resposta, "settings", "rosterSettings", "isUsingUndroppableList"
        ),
    )


def comparar_regras(esperadas: Regras, lidas: Regras) -> list[str]:
    """Descreve cada diferença. Lista vazia quer dizer que são iguais."""
    diferencas: list[str] = []

    def comparar(nome: str, esperado: object, lido: object) -> None:
        if esperado != lido:
            diferencas.append(f"{nome}: esperava {esperado}, a ESPN diz {lido}")

    comparar("número de equipas", esperadas.equipas, lidas.equipas)
    comparar("formato", esperadas.formato, lidas.formato)
    for nome in sorted(esperadas.pontos.keys() | lidas.pontos.keys()):
        comparar(f"pontos por {nome}", esperadas.pontos.get(nome), lidas.pontos.get(nome))
    for nome in sorted(esperadas.lugares.keys() | lidas.lugares.keys()):
        comparar(f"lugares {nome}", esperadas.lugares.get(nome), lidas.lugares.get(nome))
    comparar("máximo de postes", esperadas.maximo_postes, lidas.maximo_postes)
    comparar("jogos por semana", esperadas.jogos_por_semana, lidas.jogos_por_semana)
    comparar(
        "contratações por semana", esperadas.contratacoes_por_semana, lidas.contratacoes_por_semana
    )
    comparar("lista de intocáveis", esperadas.lista_intocaveis, lidas.lista_intocaveis)
    return diferencas


def _ler_pontos(itens: list[object]) -> dict[str, Decimal]:
    pontos: dict[str, Decimal] = {}
    for item in itens:
        numero = ler_inteiro(item, "statId")
        nome = ESTATISTICAS.get(numero)
        if nome is None:
            raise ErroResposta(f"a liga pontua uma estatística que não conhecemos ({numero})")
        if nome in pontos:
            raise ErroResposta(f"a pontuação de {nome} aparece repetida")
        # Pontos diferentes por posição, ou invertidos, davam totais errados.
        if isinstance(item, dict) and (item.get("pointsOverrides") or item.get("isReverseItem")):
            raise ErroResposta(f"a pontuação de {nome} tem uma exceção que não sabemos calcular")
        pontos[nome] = ler_decimal(item, "points")
    return pontos


def _ler_lugares(contagens: dict[str, object]) -> dict[str, int]:
    lugares: dict[str, int] = {}
    for numero in contagens:
        quantidade = ler_inteiro(contagens, numero)
        if quantidade == 0:
            continue
        nome = LUGARES.get(int(numero)) if numero.isdecimal() else None
        if nome is None:
            raise ErroResposta(f"a liga usa um lugar que não conhecemos ({numero})")
        lugares[nome] = quantidade
    return lugares


def _ler_limite_de_jogos(limites: dict[str, object]) -> int:
    if list(limites) != [TODOS_OS_LUGARES]:
        raise ErroResposta("o limite de jogos não é um só para todos os lugares")
    if ler_inteiro(limites, TODOS_OS_LUGARES, "statId") != JOGOS_FEITOS:
        raise ErroResposta("o limite da liga não é em jogos feitos")
    return _por_semana(ler_decimal(limites, TODOS_OS_LUGARES, "limitValue"), "limite de jogos")


def _ler_contratacoes(definicoes: dict[str, object]) -> int:
    if not ler_booleano(definicoes, "matchupLimitPerScoringPeriod"):
        raise ErroResposta("o limite de contratações não é por dia, como esperávamos")
    return _por_semana(ler_decimal(definicoes, "matchupAcquisitionLimit"), "contratações")


def _por_semana(por_dia: Decimal, nome: str) -> int:
    """A ESPN guarda os limites por dia: 34 jogos por semana aparecem como 4,857."""
    total = por_dia * DIAS_POR_SEMANA
    inteiro = round(total)
    if inteiro < 0 or abs(total - inteiro) > Decimal("0.001"):
        raise ErroResposta(f"não percebemos o valor de {nome} ({por_dia} por dia)")
    return inteiro
