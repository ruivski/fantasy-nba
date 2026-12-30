"""Escolhe os melhores jogos da semana, com as posições de cada dia e o limite de jogos.

Funciona assim: do jogo com mais pontos esperados para o que tem menos, fica com cada um
que ainda caiba. "Caber" admite trocar de lugar quem já lá está: um PG pode passar para UTIL.

Ir sempre ao melhor costuma falhar em problemas destes. Aqui dá o ótimo, porque os conjuntos
que cabem formam um matroide: aceitar um jogo bom nunca obriga a perder mais do que um pior.
"""

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from decimal import Decimal

from fantasy_nba.liga import FORA_DO_CINCO


@dataclass(frozen=True)
class JogoPossivel:
    jogador: int
    nome: str
    dia: int
    lugares: frozenset[str]  # onde o jogador pode ser titular
    pontos: Decimal  # esperados
    fixo: bool = False  # titular com o jogo já começado: ninguém lhe tira o lugar


@dataclass(frozen=True)
class JogoEscolhido:
    jogo: JogoPossivel
    lugar: str


def escolher_melhores(
    jogos: Iterable[JogoPossivel], lugares: Mapping[str, int], limite: int
) -> list[JogoEscolhido]:
    """Os jogos que somam mais pontos esperados, por dia e do melhor para o pior.

    Os fixos entram primeiro. Continua a dar o ótimo entre o que ainda se pode mudar.
    """
    # Com o limite atingido, nem os jogos já começados contam.
    if limite <= 0:
        return []
    titulares = [
        lugar
        for lugar, quantos in lugares.items()
        if lugar not in FORA_DO_CINCO
        for _ in range(quantos)
    ]
    ocupacao: dict[int, dict[int, JogoPossivel]] = {}
    vistos: set[tuple[int, int]] = set()
    escolhidos = 0
    # Desempate pelo dia e pelo jogador, para o resultado ser sempre o mesmo.
    for jogo in sorted(jogos, key=lambda j: (not j.fixo, -j.pontos, j.dia, j.jogador)):
        if (jogo.jogador, jogo.dia) in vistos:
            raise ValueError(f"{jogo.nome} aparece duas vezes no dia {jogo.dia}")
        vistos.add((jogo.jogador, jogo.dia))
        # O dia em que se atinge o limite conta todo, por isso os fixos contam sempre.
        if not jogo.fixo and (escolhidos >= limite or jogo.pontos <= 0):
            continue
        # Um fixo que afinal não jogou ocupa o lugar, mas não gasta um jogo.
        if _sentar(jogo, titulares, ocupacao.setdefault(jogo.dia, {}), set()) and jogo.pontos > 0:
            escolhidos += 1
    resultado = [
        JogoEscolhido(jogo, titulares[posicao])
        for do_dia in ocupacao.values()
        for posicao, jogo in do_dia.items()
        if jogo.pontos > 0
    ]
    return sorted(resultado, key=lambda e: (e.jogo.dia, -e.jogo.pontos, e.jogo.jogador))


def _sentar(
    jogo: JogoPossivel, titulares: list[str], do_dia: dict[int, JogoPossivel], tentados: set[int]
) -> bool:
    """Arranja um lugar, mudando outros de lugar se for preciso. Ninguém sai do cinco."""
    for posicao, lugar in enumerate(titulares):
        if lugar not in jogo.lugares or posicao in tentados:
            continue
        tentados.add(posicao)
        ocupante = do_dia.get(posicao)
        if ocupante is None or _sentar(ocupante, titulares, do_dia, tentados):
            do_dia[posicao] = jogo
            return True
    return False
