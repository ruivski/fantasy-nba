from decimal import Decimal

import pytest

from fantasy_nba.historico import Historico, JogoFeito
from fantasy_nba.liga import Jogador
from fantasy_nba.olheiro import Noite, escrever_olheiro, observar
from fantasy_nba.trocas import Troca

ONTEM = 20
CINCO = Decimal(5)


def _historico(
    pontos: list[int], minutos: list[int] | None = None, numero: int = 1, ultimo: int = ONTEM
) -> Historico:
    """Um jogo por dia, o último no dia `ultimo`."""
    minutos = minutos or [30] * len(pontos)
    primeiro = ultimo - len(pontos) + 1
    jogos = tuple(
        JogoFeito(primeiro + i, 7, Decimal(m), True, Decimal(p))
        for i, (p, m) in enumerate(zip(pontos, minutos, strict=True))
    )
    return Historico(numero, f"Jogador {numero}", 7, "ACTIVE", None, False, jogos)


def _jogador(numero: int) -> Jogador:
    return Jogador(
        numero, f"Jogador {numero}", ("PG",), False, frozenset({"UTIL"}), "ACTIVE", 7, None
    )


def _troca(sai: int, entra: int, ganho: int) -> Troca:
    return Troca(_jogador(entra), _jogador(sai), ONTEM + 1, Decimal(ganho), ())


# 10 jogos antes da fase, com um de 60 para haver um recorde a bater. Média: 30.
ANTES = [60, *[30] * 5, *[22, 23, 22, 23]]
MA_FASE = [*ANTES, 20, 20, 20, 20, 15]


@pytest.mark.parametrize(
    ("ultimos", "esperada"),
    [
        ([30, 30, 30, 30, 61], Noite.RECORDE),
        ([30, 30, 30, 30, 60], Noite.EM_ALTA),  # igualar não é recorde
        ([30, 30, 30, 30, 42], Noite.EM_ALTA),
        ([30, 30, 30, 30, 41], Noite.NORMAL),
        ([20, 20, 20, 20, 15], Noite.EM_BAIXA),
        ([35, 35, 35, 35, 15], Noite.PARA_ESQUECER),  # vinha bem
        ([20, 20, 20, 20, 25], Noite.NORMAL),  # vinha mal, mas ontem não foi mau
    ],
)
def test_classifica_a_noite(ultimos: list[int], esperada: Noite) -> None:
    [nota] = observar([_historico([*ANTES, *ultimos])], ONTEM)

    assert nota.normal == 30
    assert nota.noite is esperada


def test_so_conta_quem_jogou_ontem() -> None:
    jogou_antes = _historico(MA_FASE, ultimo=ONTEM - 1)
    # O jogo de hoje já pode vir nos dados, e ainda não acabou.
    ja_joga_hoje = _historico([*ANTES, 30, 30, 30, 30, 61, 2], numero=2, ultimo=ONTEM + 1)

    notas = observar([jogou_antes, ja_joga_hoje], ONTEM)

    assert [(nota.jogador, nota.pontos) for nota in notas] == [(2, Decimal(61))]
    assert escrever_olheiro([], [], CINCO, ONTEM) == []


def test_com_poucos_jogos_nao_da_opiniao() -> None:
    assert observar([_historico([30] * 12)], ONTEM) == []
    assert len(observar([_historico([30] * 13)], ONTEM)) == 1


def test_ma_fase_diz_se_perdeu_minutos() -> None:
    def linha(minutos_da_fase: int) -> str:
        minutos = [30] * 10 + [minutos_da_fase] * 5
        return escrever_olheiro(observar([_historico(MA_FASE, minutos)], ONTEM), [], CINCO, ONTEM)[
            0
        ]

    assert "Joga menos 10 minutos por jogo" in linha(20)
    assert "Não é por falta de minutos" in linha(29)
    # Uma má fase sozinha não chega para aconselhar uma troca.
    assert "Considera trocar" not in linha(20) + linha(29)


def test_so_aconselha_trocas_que_compensam() -> None:
    notas = observar([_historico(MA_FASE)], ONTEM)

    def linha(*trocas: Troca) -> str:
        return escrever_olheiro(notas, trocas, CINCO, ONTEM)[0]

    assert "Considera trocar por Jogador 8: +9" in linha(
        _troca(2, 7, 12), _troca(1, 8, 9), _troca(1, 9, 6)
    )
    assert "Considera trocar" not in linha(_troca(1, 8, 4))
    assert "Considera trocar" not in linha(_troca(2, 7, 12))


def test_no_maximo_dois_bons_e_dois_maus() -> None:
    em_alta = [_historico([*ANTES, 30, 30, 30, 30, 50 + n], numero=n) for n in range(1, 5)]
    maus = [_historico([*ANTES, 35, 35, 35, 35, n], numero=n) for n in range(5, 9)]
    em_baixa = _historico(MA_FASE, numero=9)

    linhas = escrever_olheiro(observar([*em_alta, *maus, em_baixa], ONTEM), [], CINCO, ONTEM)

    # A má fase passa à frente de noites piores.
    assert [linha.split(":")[0] for linha in linhas] == [
        "🔥 Jogador 4",
        "🔥 Jogador 3",
        "📉 Jogador 9",
        "🧊 Jogador 5",
    ]


def test_noite_calma_mostra_so_o_melhor() -> None:
    historicos = [_historico([*ANTES, 30, 30, 30, 30, 30 + n], numero=n) for n in (1, 2)]

    [linha] = escrever_olheiro(observar(historicos, ONTEM), [], CINCO, ONTEM)

    assert "Jogador 2, com 32 pontos" in linha
