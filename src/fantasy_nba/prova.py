"""Compara os nossos pontos com os da ESPN nos confrontos fechados. Sem rede."""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from decimal import Decimal

from fantasy_nba.campos import (
    ler_decimal,
    ler_inteiro,
    ler_lista,
    ler_objeto,
    ler_texto,
    tem_valor,
)
from fantasy_nba.erros import ErroResposta
from fantasy_nba.jogos import interpretar_estatisticas
from fantasy_nba.liga import FORA_DO_CINCO
from fantasy_nba.pontos import Estatisticas, calcular_pontos
from fantasy_nba.regras import JOGOS_FEITOS, LUGARES, TODOS_OS_LUGARES

TOLERANCIA = Decimal("0.01")
ESTATISTICAS_REAIS = 0  # a ESPN usa 1 para as projeções
VENCEDORES = {"HOME": 0, "AWAY": 1, "TIE": None}


@dataclass(frozen=True)
class LadoFechado:
    equipa: int
    total: Decimal
    ajuste: Decimal  # correção feita à mão pelo gestor da liga
    jogos: int
    pontos_por_dia: Mapping[int, Decimal]


@dataclass(frozen=True)
class ConfrontoFechado:
    numero: int
    lados: tuple[LadoFechado, LadoFechado]
    vencedor: int | None  # None: empate


@dataclass(frozen=True)
class Participacao:
    """Um jogador do plantel num dia. `jogo` é None se não jogou."""

    nome: str
    titular: bool
    jogo: Estatisticas | None
    pontos_espn: Decimal


type PlanteisDoDia = Mapping[int, Sequence[Participacao]]


@dataclass
class Relatorio:
    comparados: dict[str, int] = field(default_factory=dict)
    diferencas: list[str] = field(default_factory=list)
    ajustes: list[tuple[int, int, Decimal]] = field(default_factory=list)

    @property
    def passou(self) -> bool:
        """Sem nada comparado não há prova."""
        return bool(self.comparados) and not self.diferencas

    def comparar(self, tipo: str, onde: str, nosso: Decimal, espn: Decimal) -> None:
        self.comparados[tipo] = self.comparados.get(tipo, 0) + 1
        if abs(nosso - espn) > TOLERANCIA:
            self.diferencas.append(f"{tipo}, {onde}: nós {nosso}, ESPN {espn}")


def interpretar_confrontos_fechados(resposta: object) -> list[ConfrontoFechado]:
    fechados: list[ConfrontoFechado] = []
    for dados in ler_lista(resposta, "schedule"):
        resultado = ler_texto(dados, "winner")
        # Nos playoffs, uma equipa sem adversário não tem confronto para comparar.
        if resultado == "UNDECIDED" or not (tem_valor(dados, "home") and tem_valor(dados, "away")):
            continue
        if resultado not in VENCEDORES:
            raise ErroResposta(f"resultado de confronto desconhecido ({resultado})")
        lados = (_ler_lado(ler_objeto(dados, "home")), _ler_lado(ler_objeto(dados, "away")))
        posicao = VENCEDORES[resultado]
        fechados.append(
            ConfrontoFechado(
                numero=ler_inteiro(dados, "matchupPeriodId"),
                lados=lados,
                vencedor=None if posicao is None else lados[posicao].equipa,
            )
        )
    return fechados


def dias_por_confronto(confrontos: Sequence[ConfrontoFechado]) -> dict[int, list[int]]:
    """Os dias de cada confronto. Um dia em falta no meio dá erro."""
    dias: dict[int, set[int]] = {}
    for confronto in confrontos:
        for lado in confronto.lados:
            dias.setdefault(confronto.numero, set()).update(lado.pontos_por_dia)
    for numero, conjunto in dias.items():
        if not conjunto or len(conjunto) != max(conjunto) - min(conjunto) + 1:
            raise ErroResposta(f"faltam dias no confronto {numero}")
    return {numero: sorted(conjunto) for numero, conjunto in sorted(dias.items())}


def interpretar_planteis_do_dia(resposta: object, dia: int) -> dict[int, list[Participacao]]:
    planteis: dict[int, list[Participacao]] = {}
    for dados in ler_lista(resposta, "schedule"):
        for nome in ("home", "away"):
            if not tem_valor(dados, nome):
                continue
            lado = ler_objeto(dados, nome)
            equipa = ler_inteiro(lado, "teamId")
            entradas = ler_lista(lado, "rosterForCurrentScoringPeriod", "entries")
            if not entradas:
                raise ErroResposta(f"o plantel da equipa {equipa} veio vazio no dia {dia}")
            planteis[equipa] = [_ler_participacao(entrada, dia) for entrada in entradas]
    return planteis


def provar(
    confrontos: Sequence[ConfrontoFechado],
    planteis: Mapping[int, PlanteisDoDia],
    pontos_por: Mapping[str, Decimal],
) -> Relatorio:
    """Refaz cada confronto a partir das estatísticas e regista todas as diferenças."""
    relatorio = Relatorio()
    dias = dias_por_confronto(confrontos)
    for confronto in confrontos:
        totais: dict[int, Decimal] = {}
        for lado in confronto.lados:
            onde = f"confronto {confronto.numero}, equipa {lado.equipa}"
            soma, jogos = Decimal(0), 0
            for dia in dias[confronto.numero]:
                do_dia, jogos_do_dia = _provar_dia(
                    relatorio, f"{onde}, dia {dia}", planteis[dia][lado.equipa], pontos_por
                )
                espn = lado.pontos_por_dia.get(dia, Decimal(0))
                relatorio.comparar("dia", f"{onde}, dia {dia}", do_dia, espn)
                soma += do_dia
                jogos += jogos_do_dia
            totais[lado.equipa] = soma + lado.ajuste
            relatorio.comparar("total final", onde, totais[lado.equipa], lado.total)
            relatorio.comparar("número de jogos", onde, Decimal(jogos), Decimal(lado.jogos))
            if lado.ajuste:
                relatorio.ajustes.append((confronto.numero, lado.equipa, lado.ajuste))
        _provar_vencedor(relatorio, confronto, totais)
    return relatorio


def _provar_dia(
    relatorio: Relatorio,
    onde: str,
    plantel: Sequence[Participacao],
    pontos_por: Mapping[str, Decimal],
) -> tuple[Decimal, int]:
    """Compara cada jogador, também os do banco. Devolve pontos e jogos só dos titulares."""
    soma, jogos = Decimal(0), 0
    for participacao in plantel:
        if participacao.jogo is None:
            continue
        nossos = calcular_pontos(participacao.jogo, pontos_por)
        relatorio.comparar(
            "jogo de um jogador", f"{onde}, {participacao.nome}", nossos, participacao.pontos_espn
        )
        if participacao.titular:
            soma += nossos
            jogos += 1
    return soma, jogos


def _provar_vencedor(
    relatorio: Relatorio, confronto: ConfrontoFechado, totais: Mapping[int, Decimal]
) -> None:
    primeiro, segundo = (lado.equipa for lado in confronto.lados)
    if abs(totais[primeiro] - totais[segundo]) <= TOLERANCIA:
        nosso = None
    else:
        nosso = primeiro if totais[primeiro] > totais[segundo] else segundo
    relatorio.comparados["vencedor"] = relatorio.comparados.get("vencedor", 0) + 1
    if nosso != confronto.vencedor:
        relatorio.diferencas.append(
            f"vencedor, confronto {confronto.numero}: nós {nosso}, ESPN {confronto.vencedor}"
        )


def _ler_lado(dados: dict[str, object]) -> LadoFechado:
    por_dia = ler_objeto(dados, "pointsByScoringPeriod")
    caminho = ("cumulativeScore", "statBySlot", TODOS_OS_LUGARES)
    if ler_inteiro(dados, *caminho, "statId") != JOGOS_FEITOS:
        raise ErroResposta("o limite do confronto não é em jogos feitos")
    return LadoFechado(
        equipa=ler_inteiro(dados, "teamId"),
        total=ler_decimal(dados, "totalPoints"),
        ajuste=ler_decimal(dados, "adjustment"),
        jogos=int(ler_decimal(dados, *caminho, "value")),
        pontos_por_dia={int(dia): ler_decimal(por_dia, dia) for dia in por_dia},
    )


def _ler_participacao(entrada: object, dia: int) -> Participacao:
    lugar = LUGARES.get(ler_inteiro(entrada, "lineupSlotId"))
    if lugar is None:
        raise ErroResposta("há um jogador num lugar que não conhecemos")
    jogador = ler_objeto(entrada, "playerPoolEntry", "player")
    nome = ler_texto(jogador, "fullName")
    blocos = [
        bloco
        for bloco in ler_lista(jogador, "stats")
        if ler_inteiro(bloco, "statSourceId") == ESTATISTICAS_REAIS
        and ler_inteiro(bloco, "scoringPeriodId") == dia
    ]
    if len(blocos) > 1:
        raise ErroResposta(f"{nome} tem mais do que um jogo no dia {dia}")
    titular = lugar not in FORA_DO_CINCO
    if not blocos:
        return Participacao(nome, titular, jogo=None, pontos_espn=Decimal(0))
    pontos = ler_decimal(blocos[0], "appliedTotal")
    estatisticas = ler_objeto(blocos[0], "stats")
    if not estatisticas:
        # A equipa jogou, o jogador não.
        if pontos != 0:
            raise ErroResposta(f"{nome} tem pontos no dia {dia}, mas não tem estatísticas")
        return Participacao(nome, titular, jogo=None, pontos_espn=pontos)
    return Participacao(nome, titular, interpretar_estatisticas(estatisticas), pontos)
