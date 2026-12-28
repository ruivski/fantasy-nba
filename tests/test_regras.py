import json
from collections.abc import Callable
from dataclasses import replace
from decimal import Decimal
from pathlib import Path
from typing import Any

import pytest

from fantasy_nba.erros import ErroResposta
from fantasy_nba.regras import REGRAS_ESPERADAS, comparar_regras, interpretar_regras

FICHEIRO = Path(__file__).parent / "dados" / "regras.json"


@pytest.fixture
def resposta() -> Any:
    return json.loads(FICHEIRO.read_text(encoding="utf-8"))


def test_resposta_gravada_da_as_regras_da_liga(resposta: Any) -> None:
    assert interpretar_regras(resposta) == REGRAS_ESPERADAS


def test_comparar_mostra_cada_diferenca() -> None:
    sem_triplo_duplo = {n: p for n, p in REGRAS_ESPERADAS.pontos.items() if n != "TD"}
    lidas = replace(
        REGRAS_ESPERADAS,
        jogos_por_semana=30,
        pontos={**sem_triplo_duplo, "AST": Decimal("2")},
    )

    assert comparar_regras(REGRAS_ESPERADAS, REGRAS_ESPERADAS) == []
    assert comparar_regras(REGRAS_ESPERADAS, lidas) == [
        "pontos por AST: esperava 1.75, a ESPN diz 2",
        "pontos por TD: esperava 5, a ESPN diz None",
        "jogos por semana: esperava 34, a ESPN diz 30",
    ]


def _apagar_pontos(s: Any) -> None:
    del s["scoringSettings"]["scoringItems"][0]["points"]


def _estatistica_nova(s: Any) -> None:
    s["scoringSettings"]["scoringItems"][0]["statId"] = 999


def _pontos_por_posicao(s: Any) -> None:
    s["scoringSettings"]["scoringItems"][0]["pointsOverrides"] = {"4": 2.0}


def _limite_estranho(s: Any) -> None:
    s["rosterSettings"]["lineupSlotStatLimits"]["15"]["limitValue"] = 4.9


def _lugar_novo(s: Any) -> None:
    s["rosterSettings"]["lineupSlotCounts"]["99"] = 1


def _tipo_trocado(s: Any) -> None:
    s["size"] = "6"


@pytest.mark.parametrize(
    ("estragar", "mensagem"),
    [
        (_apagar_pontos, "falta o campo points"),
        (_estatistica_nova, "não conhecemos"),
        (_pontos_por_posicao, "exceção"),
        (_limite_estranho, "limite de jogos"),
        (_lugar_novo, "não conhecemos"),
        (_tipo_trocado, "número inteiro"),
    ],
)
def test_resposta_inesperada_da_erro(
    resposta: Any,
    estragar: Callable[[Any], None],
    mensagem: str,
) -> None:
    estragar(resposta["settings"])

    with pytest.raises(ErroResposta, match=mensagem):
        interpretar_regras(resposta)
