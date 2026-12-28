from datetime import UTC, date, datetime, timedelta

import pytest

from fantasy_nba.calendario import (
    Calendario,
    dias_do_confronto,
    dividir_em_semanas,
    interpretar_calendario,
    interpretar_semanas_por_confronto,
)
from fantasy_nba.erros import ErroResposta
from fantasy_nba.limite import calcular_limite

# Os dias sem jogos da época 2026-27, com a pausa do All-Star de 123 a 128.
SEM_JOGOS = {15, 38, 51, 53, 66, *range(123, 129), 173}
EPOCA = Calendario(
    primeira_data=date(2026, 10, 20),
    ultimo_dia=174,
    equipas_por_dia={d: frozenset({1, 2}) for d in range(1, 175) if d not in SEM_JOGOS},
)
SEMANAS = {**{n: [n] for n in range(1, 21)}, 21: [21, 22], 22: [23, 24]}


def _jogo(dia: int, inicio: datetime) -> dict[str, int]:
    return {
        "scoringPeriodId": dia,
        "date": int(inicio.timestamp() * 1000),
        "homeProTeamId": 7,
        "awayProTeamId": 9,
    }


def _resposta(jogos: dict[str, list[dict[str, int]]]) -> dict[str, object]:
    return {"settings": {"proTeams": [{"id": 7, "proGamesByScoringPeriod": jogos}]}}


def test_le_as_equipas_que_jogam_em_cada_dia() -> None:
    # 01:30 UTC do dia 21 ainda é dia 20 nos Estados Unidos.
    noite = datetime(2026, 10, 21, 1, 30, tzinfo=UTC)
    dois_dias_depois = noite + timedelta(days=2)
    calendario = interpretar_calendario(
        _resposta({"1": [_jogo(1, noite)], "3": [_jogo(3, dois_dias_depois)]})
    )

    assert calendario.primeira_data == date(2026, 10, 20)
    assert calendario.ultimo_dia == 3
    assert [calendario.joga(7, dia) for dia in (1, 2, 3)] == [True, False, True]
    assert not calendario.joga(8, 1)
    assert calendario.adversarios == {(7, 1): 9, (7, 3): 9}


def test_jogo_de_outras_equipas_da_erro() -> None:
    jogo = {**_jogo(1, datetime(2026, 10, 21, 1, 30, tzinfo=UTC)), "homeProTeamId": 8}

    with pytest.raises(ErroResposta, match="equipa 7"):
        interpretar_calendario(_resposta({"1": [jogo]}))


def test_dia_que_nao_bate_com_a_data_da_erro() -> None:
    noite = datetime(2026, 10, 21, 1, 30, tzinfo=UTC)

    with pytest.raises(ErroResposta, match="não batem certo"):
        interpretar_calendario(_resposta({"1": [_jogo(1, noite)], "2": [_jogo(2, noite)]}))


def test_calendario_vazio_da_erro() -> None:
    with pytest.raises(ErroResposta, match="vazio"):
        interpretar_calendario(_resposta({}))


@pytest.mark.parametrize(
    ("confronto", "primeiro", "ultimo", "limite"),
    [
        (1, 1, 6, 29),  # a época começou numa terça
        (2, 7, 13, 34),
        (8, 49, 55, 24),  # dois dias sem jogos
        (18, 119, 132, 38),  # duas semanas juntas pelo All-Star, só 8 dias com jogos
        (19, 133, 139, 34),
        (21, 147, 160, 68),  # playoffs: duas semanas
        (22, 161, 174, 63),
    ],
)
def test_dias_e_limite_de_cada_confronto(
    confronto: int, primeiro: int, ultimo: int, limite: int
) -> None:
    dias = dias_do_confronto(EPOCA, SEMANAS, confronto)

    assert dias == list(range(primeiro, ultimo + 1))
    assert calcular_limite(EPOCA, dias, jogos_por_semana=34) == limite


def test_semanas_cobrem_a_epoca_sem_buracos() -> None:
    dias = [dia for semana in dividir_em_semanas(EPOCA) for dia in semana]

    assert dias == list(range(1, 175))


def test_numero_de_semanas_diferente_do_da_liga_da_erro() -> None:
    with pytest.raises(ErroResposta, match="25 semanas"):
        dias_do_confronto(EPOCA, {1: [1], 2: [25]}, 1)
    with pytest.raises(ErroResposta, match="confronto 30"):
        dias_do_confronto(EPOCA, SEMANAS, 30)


def test_le_as_semanas_de_cada_confronto() -> None:
    def resposta(periodos: object) -> object:
        return {"settings": {"scheduleSettings": {"matchupPeriods": periodos}}}

    assert interpretar_semanas_por_confronto(resposta({"21": [21, 22]})) == {21: [21, 22]}
    with pytest.raises(ErroResposta, match="semanas válidas"):
        interpretar_semanas_por_confronto(resposta({"1": []}))
