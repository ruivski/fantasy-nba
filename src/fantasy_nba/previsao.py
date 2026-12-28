"""Pontos esperados de cada jogo: a hipótese de jogar vezes o que faz se jogar."""

from collections.abc import Iterable, Sequence
from decimal import Decimal

from fantasy_nba.calendario import Calendario
from fantasy_nba.liga import Jogador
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


def _se_jogar(jogador: Jogador, dia: int, papeis: Papeis) -> Decimal:
    previstos = papeis.pontos_se_jogar(jogador.id, dia)
    if previstos is not None:
        return previstos
    # Poucos jogos para saber o papel dele: fica a média da época.
    return jogador.media or Decimal(0)
