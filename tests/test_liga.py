import json
from decimal import Decimal
from pathlib import Path
from typing import Any

import pytest

from fantasy_nba.erros import ErroResposta
from fantasy_nba.liga import (
    encontrar_minha_equipa,
    interpretar_confronto,
    interpretar_equipas,
    interpretar_livres,
)

DADOS = Path(__file__).parent / "dados"
EPOCA = 2027


def _ler(nome: str) -> Any:
    return json.loads((DADOS / nome).read_text(encoding="utf-8"))


@pytest.fixture
def semana() -> Any:
    return _ler("semana.json")


def _confronto_atual(semana: Any) -> Any:
    return next(c for c in semana["schedule"] if c["matchupPeriodId"] == 10)


def test_encontra_a_equipa_pelo_dono(semana: Any) -> None:
    assert encontrar_minha_equipa(semana, "{dono-1}") == 1
    with pytest.raises(ErroResposta, match="encontrei 0"):
        encontrar_minha_equipa(semana, "{outra-pessoa}")


def test_le_o_plantel_com_lugar_estado_e_media(semana: Any) -> None:
    equipa = interpretar_equipas(semana, EPOCA)[1]
    doncic = next(m for m in equipa.plantel if m.jogador.nome == "Luka Doncic")

    assert len(equipa.plantel) == 14
    assert sum(membro.titular for membro in equipa.plantel) == 7
    assert (doncic.lugar, doncic.titular, doncic.jogador.estado) == ("UTIL", True, "OUT")
    assert doncic.jogador.posicoes == ("PG",)
    assert doncic.jogador.media is not None


def test_confronto_atual_usa_os_pontos_ao_vivo(semana: Any) -> None:
    confronto = interpretar_confronto(semana, interpretar_equipas(semana, EPOCA), 1)

    assert (confronto.meu.equipa.id, confronto.adversario.equipa.id) == (1, 2)
    assert (confronto.meu.pontos, confronto.meu.jogos) == (Decimal("926.1"), 28)
    assert confronto.meu.limite_atingido is False
    assert (confronto.adversario.pontos, confronto.adversario.jogos) == (Decimal("1197.5"), 29)
    assert confronto.adversario.pontos_ate_ontem == Decimal("945.8")
    assert confronto.adversario.limite_atingido is True


def test_confronto_fechado_usa_o_total_final(semana: Any) -> None:
    lado = _confronto_atual(semana)["home"]
    del lado["totalPointsLive"], lado["cumulativeScoreLive"]

    confronto = interpretar_confronto(semana, interpretar_equipas(semana, EPOCA), 1)

    assert (confronto.meu.pontos, confronto.meu.jogos) == (Decimal("752.85"), 22)


def test_confronto_por_comecar_tem_zero_jogos(semana: Any) -> None:
    lado = _confronto_atual(semana)["home"]
    del lado["totalPointsLive"], lado["cumulativeScoreLive"]
    lado["totalPoints"] = 0.0
    lado["cumulativeScore"]["statBySlot"] = None

    confronto = interpretar_confronto(semana, interpretar_equipas(semana, EPOCA), 1)

    assert (confronto.meu.pontos, confronto.meu.jogos) == (Decimal(0), 0)


def test_pontos_sem_numero_de_jogos_da_erro(semana: Any) -> None:
    _confronto_atual(semana)["home"]["cumulativeScoreLive"]["statBySlot"] = None

    with pytest.raises(ErroResposta, match="falta o número de jogos"):
        interpretar_confronto(semana, interpretar_equipas(semana, EPOCA), 1)


def test_semana_sem_adversario_da_erro(semana: Any) -> None:
    del _confronto_atual(semana)["away"]

    with pytest.raises(ErroResposta, match="não tens adversário"):
        interpretar_confronto(semana, interpretar_equipas(semana, EPOCA), 1)


def test_media_em_falta_so_e_aceite_a_quem_nao_jogou(semana: Any) -> None:
    jogador = semana["teams"][0]["roster"]["entries"][0]["playerPoolEntry"]["player"]
    del jogador["stats"][0]["appliedAverage"]
    with pytest.raises(ErroResposta, match="falta a média"):
        interpretar_equipas(semana, EPOCA)

    jogador["stats"] = []
    assert interpretar_equipas(semana, EPOCA)[2].plantel[0].jogador.media is None


def test_le_os_livres_e_recusa_quem_tem_equipa() -> None:
    dados = _ler("livres.json")
    dados["players"][1]["status"] = "WAIVERS"

    livres = interpretar_livres(dados, EPOCA)
    assert [livre.em_espera for livre in livres] == [False, True, False, False, False]

    dados["players"][0]["status"] = "ONTEAM"
    with pytest.raises(ErroResposta, match="não está livre"):
        interpretar_livres(dados, EPOCA)


def test_le_a_forma_dos_ultimos_30_dias(semana: Any) -> None:
    equipas = interpretar_equipas(semana, EPOCA).values()
    por_nome = {m.jogador.nome: m.jogador for equipa in equipas for m in equipa.plantel}

    boozer = por_nome["Cameron Boozer"]
    assert boozer.jogos_30_dias == 4
    assert boozer.media_30_dias is not None
    assert round(boozer.media_30_dias, 1) == Decimal("18.6")


def test_sem_jogos_nos_30_dias_e_diferente_de_nao_saber(semana: Any) -> None:
    jogador = semana["teams"][0]["roster"]["entries"][0]["playerPoolEntry"]["player"]
    recente = next(bloco for bloco in jogador["stats"] if bloco["id"] == "032027")

    recente["stats"] = {}
    membro = next(iter(interpretar_equipas(semana, EPOCA).values())).plantel[0]
    assert (membro.jogador.jogos_30_dias, membro.jogador.media_30_dias) == (0, None)

    jogador["stats"].remove(recente)
    membro = next(iter(interpretar_equipas(semana, EPOCA).values())).plantel[0]
    assert (membro.jogador.jogos_30_dias, membro.jogador.media_30_dias) == (None, None)
