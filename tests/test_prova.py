import json
from collections.abc import Callable
from decimal import Decimal
from pathlib import Path
from typing import Any

import pytest

from fantasy_nba.erros import ErroResposta
from fantasy_nba.prova import (
    Relatorio,
    dias_por_confronto,
    interpretar_confrontos_fechados,
    interpretar_planteis_do_dia,
    provar,
)
from fantasy_nba.regras import REGRAS_ESPERADAS

FICHEIRO = Path(__file__).parent / "dados" / "confronto.json"


@pytest.fixture
def gravado() -> Any:
    """Um confronto real e anónimo: a equipa 2 passou o limite e levou uma correção de -48."""
    return json.loads(FICHEIRO.read_text(encoding="utf-8"))


def _provar(gravado: Any) -> Relatorio:
    planteis = {
        int(dia): interpretar_planteis_do_dia(resposta, int(dia))
        for dia, resposta in gravado["dias"].items()
    }
    confrontos = interpretar_confrontos_fechados(gravado["liga"])
    return provar(confrontos, planteis, REGRAS_ESPERADAS.pontos)


def _lado(gravado: Any, equipa: int) -> Any:
    confronto = gravado["liga"]["schedule"][0]
    return next(confronto[x] for x in ("home", "away") if confronto[x]["teamId"] == equipa)


def _entradas(gravado: Any, dia: str) -> Any:
    lado = gravado["dias"][dia]["schedule"][0]["home"]
    return lado["rosterForCurrentScoringPeriod"]["entries"]


def _titular_que_jogou(gravado: Any, dia: str) -> Any:
    return next(
        entrada
        for entrada in _entradas(gravado, dia)
        if entrada["lineupSlotId"] not in (12, 13)
        and any(bloco["stats"] for bloco in entrada["playerPoolEntry"]["player"]["stats"])
    )


def test_confronto_real_com_correcao_bate_certo(gravado: Any) -> None:
    relatorio = _provar(gravado)

    assert relatorio.diferencas == []
    assert relatorio.passou
    assert relatorio.ajustes == [(2, 2, Decimal("-48.0"))]
    assert relatorio.comparados["dia"] == 14
    assert relatorio.comparados["total final"] == 2


def _mudar_estatistica(gravado: Any) -> None:
    jogador = _titular_que_jogou(gravado, "7")["playerPoolEntry"]["player"]
    jogador["stats"][0]["stats"]["3"] += 1


def _por_titular_no_banco(gravado: Any) -> None:
    _titular_que_jogou(gravado, "7")["lineupSlotId"] = 12


def _apagar_correcao(gravado: Any) -> None:
    _lado(gravado, 2)["adjustment"] = 0.0


def _trocar_vencedor(gravado: Any) -> None:
    confronto = gravado["liga"]["schedule"][0]
    confronto["winner"] = "AWAY" if confronto["winner"] == "HOME" else "HOME"


@pytest.mark.parametrize(
    ("estragar", "tipos"),
    [
        (_mudar_estatistica, {"jogo de um jogador", "dia", "total final"}),
        (_por_titular_no_banco, {"dia", "total final", "número de jogos"}),
        # Sem a correção, o vencedor deste confronto era o outro.
        (_apagar_correcao, {"total final", "vencedor"}),
        (_trocar_vencedor, {"vencedor"}),
    ],
)
def test_a_prova_apanha_cada_tipo_de_erro(
    gravado: Any, estragar: Callable[[Any], None], tipos: set[str]
) -> None:
    estragar(gravado)

    relatorio = _provar(gravado)

    assert not relatorio.passou
    assert {diferenca.split(",")[0] for diferenca in relatorio.diferencas} == tipos


def test_sem_confrontos_fechados_nao_ha_prova(gravado: Any) -> None:
    gravado["liga"]["schedule"][0]["winner"] = "UNDECIDED"

    assert not _provar(gravado).passou


def test_dia_em_falta_da_erro(gravado: Any) -> None:
    for equipa in (1, 2):
        del _lado(gravado, equipa)["pointsByScoringPeriod"]["10"]

    with pytest.raises(ErroResposta, match="faltam dias"):
        dias_por_confronto(interpretar_confrontos_fechados(gravado["liga"]))


def test_plantel_vazio_da_erro(gravado: Any) -> None:
    _entradas(gravado, "7").clear()

    with pytest.raises(ErroResposta, match="vazio"):
        _provar(gravado)


def test_pontos_sem_estatisticas_da_erro(gravado: Any) -> None:
    jogador = _titular_que_jogou(gravado, "7")["playerPoolEntry"]["player"]
    jogador["stats"][0]["stats"] = {}

    with pytest.raises(ErroResposta, match="não tem estatísticas"):
        _provar(gravado)
