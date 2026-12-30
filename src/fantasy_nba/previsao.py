"""Pontos esperados de cada jogo: a hipótese de jogar vezes o que faz se jogar."""

from collections.abc import Iterable, Sequence
from dataclasses import replace
from decimal import Decimal

from fantasy_nba.calendario import Calendario
from fantasy_nba.liga import Jogador, JogadorDoPlantel
from fantasy_nba.melhores import JogoPossivel
from fantasy_nba.papel import Papeis

# Fica no registo das sugestões, para não misturar versões quando se medir se acertaram.
VERSAO = "minutos, ausências e adversário, v2"


def prever_jogos(
    jogadores: Iterable[Jogador],
    calendario: Calendario,
    dias: Sequence[int],
    hoje: int,
    papeis: Papeis,
) -> list[JogoPossivel]:
    """Um jogo possível por jogador e dia. Quem ainda não jogou esta época vale 0."""
    return [
        JogoPossivel(
            jogador=jogador.id,
            nome=jogador.nome,
            dia=dia,
            lugares=jogador.lugares,
            pontos=_se_jogar(jogador, dia, papeis)
            * papeis.probabilidade_de_jogar(jogador.id, jogador.estado, dia),
        )
        for jogador in jogadores
        for dia in dias
        if dia >= hoje and calendario.joga(jogador.equipa_nba, dia)
    ]


def prever_plantel(
    plantel: Iterable[JogadorDoPlantel],
    calendario: Calendario,
    dias: Sequence[int],
    hoje: int,
    papeis: Papeis,
) -> list[JogoPossivel]:
    """Como prever_jogos, mas respeita os jogos de hoje que já começaram.

    Quem está no cinco fica onde está. Quem ficou no banco já não entra hoje.
    """
    jogos: list[JogoPossivel] = []
    for membro in plantel:
        for jogo in prever_jogos([membro.jogador], calendario, dias, hoje, papeis):
            if jogo.dia != hoje or not membro.jogo_comecou:
                jogos.append(jogo)
            elif membro.titular:
                jogos.append(replace(jogo, lugares=frozenset({membro.lugar}), fixo=True))
    return jogos


def _se_jogar(jogador: Jogador, dia: int, papeis: Papeis) -> Decimal:
    previstos = papeis.pontos_se_jogar(jogador.id, dia)
    if previstos is not None:
        return previstos
    # Poucos jogos para saber o papel dele: fica a média da época.
    return jogador.media or Decimal(0)
