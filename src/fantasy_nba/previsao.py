"""Pontos esperados de cada jogo. Para já, a previsão é a média da época."""

from collections.abc import Iterable, Sequence
from decimal import Decimal

from fantasy_nba.calendario import Calendario
from fantasy_nba.liga import Jogador
from fantasy_nba.melhores import JogoPossivel

# Palpite, ainda sem dados que o confirmem. Só conta para hoje: amanhã volta a ler-se o estado.
PROBABILIDADE_EM_DUVIDA = Decimal("0.5")


def probabilidade_de_jogar(estado: str, hoje: bool) -> Decimal:
    if estado == "ACTIVE":
        return Decimal(1)
    if estado == "OUT":
        # A ESPN não nos diz quando volta. Contamos com ele só quando mudar de estado.
        return Decimal(0)
    return PROBABILIDADE_EM_DUVIDA if hoje else Decimal(1)


def prever_jogos(
    jogadores: Iterable[Jogador], calendario: Calendario, dias: Sequence[int], hoje: int
) -> list[JogoPossivel]:
    """Um jogo possível por jogador e dia. Quem ainda não jogou esta época vale 0."""
    return [
        JogoPossivel(
            jogador=jogador.id,
            nome=jogador.nome,
            dia=dia,
            lugares=jogador.lugares,
            pontos=(jogador.media or Decimal(0))
            * probabilidade_de_jogar(jogador.estado, hoje=dia == hoje),
        )
        for jogador in jogadores
        for dia in dias
        if dia >= hoje and calendario.joga(jogador.equipa_nba, dia)
    ]
