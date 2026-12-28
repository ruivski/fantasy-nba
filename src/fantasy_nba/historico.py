"""O que cada jogador da NBA fez em cada jogo desta época, e quando volta de lesão. Sem rede."""

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from fantasy_nba.campos import (
    ler_booleano,
    ler_decimal,
    ler_inteiro,
    ler_lista,
    ler_objeto,
    ler_texto,
    tem_valor,
)
from fantasy_nba.erros import ErroResposta
from fantasy_nba.jogos import interpretar_estatisticas
from fantasy_nba.pontos import calcular_pontos

MINUTOS = "40"
TITULAR = "41"
UM_JOGO = 5  # statSplitTypeId
JOGO_REAL = 0  # statSourceId; 1 é projeção


@dataclass(frozen=True)
class JogoFeito:
    dia: int
    equipa_nba: int
    minutos: Decimal
    titular: bool
    pontos: Decimal


@dataclass(frozen=True)
class Historico:
    id: int
    nome: str
    equipa_nba: int
    estado: str
    regresso: date | None  # data prevista pela ESPN; None se não está lesionado
    fora_da_epoca: bool
    jogos: tuple[JogoFeito, ...]  # só os que jogou, por ordem


def interpretar_historicos(
    resposta: object, epoca: int, pontos_por: Mapping[str, Decimal]
) -> dict[int, Historico]:
    historicos: dict[int, Historico] = {}
    for dados in ler_lista(resposta, "players"):
        jogador = ler_objeto(dados, "player")
        numero = ler_inteiro(jogador, "id")
        regresso, fora_da_epoca = _ler_lesao(jogador)
        historicos[numero] = Historico(
            id=numero,
            nome=ler_texto(jogador, "fullName"),
            equipa_nba=ler_inteiro(jogador, "proTeamId"),
            # Alguns jogadores sem equipa vêm sem estado.
            estado=ler_texto(jogador, "injuryStatus")
            if tem_valor(jogador, "injuryStatus")
            else "ACTIVE",
            regresso=regresso,
            fora_da_epoca=fora_da_epoca,
            jogos=_ler_jogos(jogador, epoca, pontos_por),
        )
    if not historicos:
        raise ErroResposta("o histórico dos jogadores veio vazio")
    return historicos


def _ler_lesao(jogador: dict[str, object]) -> tuple[date | None, bool]:
    if not tem_valor(jogador, "injuryDetails"):
        return None, False
    detalhes = ler_objeto(jogador, "injuryDetails")
    fora_da_epoca = ler_booleano(detalhes, "outForSeason")
    if not tem_valor(detalhes, "expectedReturnDate"):
        return None, fora_da_epoca
    partes = ler_lista(detalhes, "expectedReturnDate")
    numeros = [parte for parte in partes if isinstance(parte, int)]
    try:
        ano, mes, dia = numeros
        return date(ano, mes, dia), fora_da_epoca
    except ValueError:
        raise ErroResposta(f"data de regresso impossível: {partes}") from None


def _ler_jogos(
    jogador: dict[str, object], epoca: int, pontos_por: Mapping[str, Decimal]
) -> tuple[JogoFeito, ...]:
    jogos: list[JogoFeito] = []
    for bloco in ler_lista(jogador, "stats"):
        if (
            ler_inteiro(bloco, "seasonId") != epoca
            or ler_inteiro(bloco, "statSourceId") != JOGO_REAL
            or ler_inteiro(bloco, "statSplitTypeId") != UM_JOGO
        ):
            continue
        estatisticas = ler_objeto(bloco, "stats")
        # A equipa jogou e ele não: a ESPN envia o jogo sem estatísticas.
        if not estatisticas or ler_decimal(estatisticas, MINUTOS) == 0:
            continue
        jogos.append(
            JogoFeito(
                dia=ler_inteiro(bloco, "scoringPeriodId"),
                equipa_nba=ler_inteiro(bloco, "proTeamId"),
                minutos=ler_decimal(estatisticas, MINUTOS),
                titular=ler_decimal(estatisticas, TITULAR) > 0,
                pontos=calcular_pontos(interpretar_estatisticas(estatisticas), pontos_por),
            )
        )
    return tuple(sorted(jogos, key=lambda jogo: jogo.dia))
