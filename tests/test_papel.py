from dataclasses import replace
from datetime import date
from decimal import Decimal
from typing import Any

import pytest

from fantasy_nba.calendario import Calendario
from fantasy_nba.erros import ErroResposta
from fantasy_nba.historico import Historico, JogoFeito, interpretar_historicos
from fantasy_nba.papel import Papeis

# O dia 1 é 1 de dezembro. A equipa 7 joga todos os dias.
CALENDARIO = Calendario(date(2026, 12, 1), 40, {d: frozenset({7}) for d in range(1, 41)})
HOJE = 21
EU, COLEGA = 1, 2


def _historico(
    numero: int,
    minutos: dict[int, int],
    estado: str = "ACTIVE",
    regresso: date | None = None,
    fora_da_epoca: bool = False,
) -> Historico:
    """Um ponto por minuto, para as contas serem fáceis de seguir."""
    jogos = tuple(
        JogoFeito(dia, 7, Decimal(quantos), quantos >= 30, Decimal(quantos))
        for dia, quantos in minutos.items()
    )
    return Historico(numero, f"Jogador {numero}", 7, estado, regresso, fora_da_epoca, jogos)


def _papeis(*historicos: Historico) -> Papeis:
    return Papeis({h.id: h for h in historicos}, CALENDARIO, HOJE)


SEMPRE_20 = dict.fromkeys(range(1, 21), 20)


def test_sem_mudancas_a_previsao_e_a_media_da_epoca() -> None:
    papeis = _papeis(_historico(EU, SEMPRE_20), _historico(COLEGA, dict.fromkeys(range(1, 21), 30)))

    assert papeis.pontos_se_jogar(EU, HOJE) == 20


def test_mais_minutos_recentes_sobem_so_um_quinto_da_diferenca() -> None:
    minutos = {**dict.fromkeys(range(1, 16), 20), **dict.fromkeys(range(16, 21), 40)}

    papel = _papeis(_historico(EU, minutos)).papel(EU)

    assert papel is not None
    assert papel.minutos_epoca == 25
    assert papel.minutos_recentes == 40
    assert papel.titular_recentes == 5
    # 25 + 0,2 * (40 - 25)
    assert _papeis(_historico(EU, minutos)).pontos_se_jogar(EU, HOJE) == 28


def test_colega_que_se_lesiona_agora_sobe_a_previsao() -> None:
    colega = _historico(COLEGA, dict.fromkeys(range(1, 21), 30), "OUT")

    # Faltam 30 minutos de um colega que nunca tinha faltado: +0,04 * 30.
    assert _papeis(_historico(EU, SEMPRE_20), colega).pontos_se_jogar(EU, HOJE) == Decimal("21.2")


def test_a_previsao_desce_quando_o_colega_pode_voltar() -> None:
    # O colega jogou até ao dia 15 e volta a 25 de dezembro (dia 25).
    colega = _historico(COLEGA, dict.fromkeys(range(1, 16), 30), "OUT", date(2026, 12, 25))
    papeis = _papeis(_historico(EU, SEMPRE_20), colega)

    antes, depois = papeis.pontos_se_jogar(EU, 24), papeis.pontos_se_jogar(EU, 25)

    assert antes is not None and depois is not None
    # A partir daí contamos com ele a metade: 0,04 * 15 minutos a menos.
    assert antes - depois == Decimal("0.6")
    papel = papeis.papel(EU)
    assert papel is not None
    assert [c.id for c in papel.colegas_fora] == [COLEGA]


def test_colega_pouco_usado_ou_que_ja_voltou_nao_aparece() -> None:
    suplente = _historico(COLEGA, dict.fromkeys(range(1, 16), 10), "OUT")
    voltou = _historico(3, dict.fromkeys(range(1, 16), 30), "ACTIVE")

    papel = _papeis(_historico(EU, SEMPRE_20), suplente, voltou).papel(EU)

    assert papel is not None
    assert papel.colegas_fora == ()


def test_nao_usa_jogos_de_hoje_nem_do_futuro() -> None:
    papeis = _papeis(_historico(EU, {**SEMPRE_20, HOJE: 48, HOJE + 1: 48}))

    assert papeis.pontos_se_jogar(EU, HOJE) == 20


def test_com_poucos_jogos_nao_inventa_um_papel() -> None:
    papeis = _papeis(_historico(EU, dict.fromkeys(range(1, 8), 20)))

    assert papeis.papel(EU) is None
    assert papeis.pontos_se_jogar(EU, HOJE) is None
    assert papeis.pontos_se_jogar(99, HOJE) is None


def test_adversario_que_cede_mais_sobe_a_previsao() -> None:
    # Contra a equipa 8 faz 30 pontos, contra a 9 faz 10: a média é 20.
    adversarios = {(7, dia): 8 if dia % 2 else 9 for dia in range(1, 41)}
    calendario = replace(CALENDARIO, adversarios=adversarios)
    minutos = {dia: 30 if dia % 2 else 10 for dia in range(1, 21)}
    papeis = Papeis({EU: _historico(EU, minutos)}, calendario, HOJE)

    # 10 jogos: (300 + 4000) / (200 + 4000), e desse efeito aproveitamos 75%.
    esperado = 1 + Decimal("0.75") * (Decimal(4300) / Decimal(4200) - 1)
    assert papeis.efeito_do_adversario(7, 21) == esperado
    assert papeis.efeito_do_adversario(7, 22) < 1
    # Sem jogo nesse dia, ou com um adversário sem dados, não mexe.
    assert papeis.efeito_do_adversario(7, 99) == 1
    previstos = papeis.pontos_se_jogar(EU, 21), papeis.pontos_se_jogar(EU, 22)
    assert previstos[0] is not None and previstos[1] is not None
    assert previstos[0] > previstos[1]


@pytest.mark.parametrize(
    ("estado", "regresso", "fora_da_epoca", "esperado"),
    [
        ("ACTIVE", None, False, ["1", "1", "1"]),
        ("DAY_TO_DAY", None, False, ["0.5", "1", "1"]),
        ("OUT", None, False, ["0", "0", "0"]),  # sem data, não contamos com ele
        ("OUT", date(2026, 12, 23), False, ["0", "0", "0.5"]),
        ("OUT", date(2026, 12, 20), False, ["0", "0.5", "0.5"]),  # a data já passou
        ("OUT", date(2026, 12, 22), True, ["0", "0", "0"]),
    ],
)
def test_hipotese_de_jogar_nos_proximos_tres_dias(
    estado: str, regresso: date | None, fora_da_epoca: bool, esperado: list[str]
) -> None:
    papeis = _papeis(_historico(EU, SEMPRE_20, estado, regresso, fora_da_epoca))

    hipoteses = [papeis.probabilidade_de_jogar(EU, estado, HOJE + n) for n in range(3)]
    assert hipoteses == [Decimal(valor) for valor in esperado]


def _bloco(dia: int, stats: dict[str, float], **outros: int) -> dict[str, object]:
    base = {"seasonId": 2027, "statSourceId": 0, "statSplitTypeId": 5}
    return {**base, "scoringPeriodId": dia, "proTeamId": 7, "stats": stats, **outros}


def _resposta(lesao: object, blocos: list[dict[str, object]]) -> dict[str, Any]:
    jogador: dict[str, object] = {
        "id": 1,
        "fullName": "Jogador 1",
        "proTeamId": 7,
        "injuryStatus": "OUT",
        "stats": blocos,
    }
    if lesao is not None:
        jogador["injuryDetails"] = lesao
    return {"players": [{"player": jogador}]}


def test_le_os_jogos_que_fez_e_a_data_de_regresso() -> None:
    zeros = {str(n): 0.0 for n in (*range(19), 40, 41, 43)}
    jogou = {**zeros, "0": 10.0, "13": 5.0, "14": 5.0, "40": 25.0, "41": 1.0}
    blocos = [
        _bloco(3, jogou),
        _bloco(1, jogou),
        _bloco(2, {}),  # não jogou
        _bloco(4, zeros),  # zero minutos
        _bloco(5, jogou, statSourceId=1),  # projeção
        _bloco(6, jogou, seasonId=2026),
        _bloco(0, jogou, statSplitTypeId=0),  # total da época
    ]
    lesao = {"expectedReturnDate": [2026, 12, 30], "outForSeason": False, "type": "Knee"}

    lido = interpretar_historicos(_resposta(lesao, blocos), 2027, {"PTS": Decimal(1)})[1]

    assert [jogo.dia for jogo in lido.jogos] == [1, 3]
    assert lido.jogos[0] == JogoFeito(1, 7, Decimal(25), True, Decimal(10))
    assert (lido.regresso, lido.fora_da_epoca) == (date(2026, 12, 30), False)


def test_historico_vazio_ou_com_data_impossivel_da_erro() -> None:
    with pytest.raises(ErroResposta, match="vazio"):
        interpretar_historicos({"players": []}, 2027, {})
    lesao = {"expectedReturnDate": [2026, 13, 1], "outForSeason": False}
    with pytest.raises(ErroResposta, match="impossível"):
        interpretar_historicos(_resposta(lesao, []), 2027, {})
