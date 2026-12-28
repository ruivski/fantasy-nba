import json
from dataclasses import replace
from decimal import Decimal
from pathlib import Path
from typing import Any

import pytest

from fantasy_nba.erros import ErroResposta
from fantasy_nba.jogos import interpretar_estatisticas
from fantasy_nba.pontos import Estatisticas, calcular_pontos, contar
from fantasy_nba.regras import REGRAS_ESPERADAS

PONTOS = REGRAS_ESPERADAS.pontos
JOGOS: list[Any] = json.loads(
    (Path(__file__).parent / "dados" / "jogos.json").read_text(encoding="utf-8")
)
VAZIO = Estatisticas(*[0] * 19)


@pytest.mark.parametrize("jogo", JOGOS, ids=[jogo["caso"] for jogo in JOGOS])
def test_jogos_reais_batem_certo_com_a_espn(jogo: Any) -> None:
    calculado = calcular_pontos(interpretar_estatisticas(jogo["stats"]), PONTOS)

    assert calculado == Decimal(str(jogo["total_espn"]))


def test_triplo_falhado_desconta_duas_vezes() -> None:
    jogo = replace(VAZIO, lancamentos_tentados=1, triplos_tentados=1)

    assert calcular_pontos(jogo, PONTOS) == Decimal("-1.05")


@pytest.mark.parametrize(
    ("jogo", "bonus"),
    [
        (replace(VAZIO, pontos=10, assistencias=9), (0, 0, 0)),
        # 6 + 4 ressaltos: só somados chegam a 10.
        (replace(VAZIO, pontos=10, ressaltos_ofensivos=6, ressaltos_defensivos=4), (1, 0, 0)),
        (replace(VAZIO, pontos=10, assistencias=10, roubos=10), (1, 1, 0)),
        (replace(VAZIO, pontos=10, assistencias=10, roubos=10, desarmes=10), (1, 1, 1)),
        # As perdas de bola não contam para os duplos.
        (replace(VAZIO, pontos=10, perdas_de_bola=10), (0, 0, 0)),
    ],
)
def test_bonus_de_duplos_acumulam(jogo: Estatisticas, bonus: tuple[int, int, int]) -> None:
    contagens = contar(jogo)

    assert (contagens["DD"], contagens["TD"], contagens["QD"]) == bonus


def test_regra_desconhecida_da_erro() -> None:
    with pytest.raises(ValueError, match="XYZ"):
        calcular_pontos(VAZIO, {**PONTOS, "XYZ": Decimal(1)})


@pytest.mark.parametrize(
    ("estragar", "mensagem"),
    [
        ({"0": None}, "devia ser um número"),
        ({"0": 1.5}, "devia ser uma contagem"),
        ({"13": 99.0}, "mais lançamentos marcados"),
        ({"3": -1.0}, "não pode ser negativo"),
    ],
)
def test_estatisticas_estragadas_dao_erro(estragar: dict[str, object], mensagem: str) -> None:
    with pytest.raises(ErroResposta, match=mensagem):
        interpretar_estatisticas({**JOGOS[0]["stats"], **estragar})


def test_estatistica_em_falta_da_erro() -> None:
    sem_pontos = {chave: valor for chave, valor in JOGOS[0]["stats"].items() if chave != "0"}

    with pytest.raises(ErroResposta, match="falta o campo 0"):
        interpretar_estatisticas(sem_pontos)
