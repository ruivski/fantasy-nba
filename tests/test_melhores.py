import random
from collections.abc import Sequence
from dataclasses import replace
from datetime import date
from decimal import Decimal
from itertools import combinations, permutations

import pytest

from fantasy_nba.calendario import Calendario
from fantasy_nba.liga import Jogador
from fantasy_nba.melhores import JogoPossivel, escolher_melhores
from fantasy_nba.papel import Papeis
from fantasy_nba.previsao import prever_jogos


def _jogo(jogador: int, pontos: int, lugares: str, dia: int = 1) -> JogoPossivel:
    return JogoPossivel(
        jogador, f"Jogador {jogador}", dia, frozenset(lugares.split()), Decimal(pontos)
    )


def test_muda_um_titular_de_lugar_para_caber_outro() -> None:
    # O 1 ocupa primeiro o PG, mas o 2 só pode jogar aí: o 1 passa para UTIL.
    jogos = [_jogo(1, 50, "PG UTIL"), _jogo(2, 20, "PG")]

    escolhidos = escolher_melhores(jogos, {"PG": 1, "UTIL": 1, "BE": 3}, limite=5)

    assert {e.jogo.jogador: e.lugar for e in escolhidos} == {1: "UTIL", 2: "PG"}


def test_o_limite_guarda_os_melhores_da_semana_toda() -> None:
    jogos = [_jogo(1, 20, "PG", 1), _jogo(1, 30, "PG", 2), _jogo(1, 40, "PG", 3)]

    escolhidos = escolher_melhores(jogos, {"PG": 1}, limite=2)

    assert [e.jogo.dia for e in escolhidos] == [2, 3]


def test_nao_usa_o_banco_nem_jogos_que_nao_dao_pontos() -> None:
    jogos = [_jogo(1, 20, "PG"), _jogo(2, 10, "PG"), _jogo(3, 0, "C"), _jogo(4, -2, "C")]

    escolhidos = escolher_melhores(jogos, {"PG": 1, "C": 1, "BE": 3, "IR": 1}, limite=9)

    assert [e.jogo.jogador for e in escolhidos] == [1]
    assert escolher_melhores(jogos, {"PG": 1}, limite=0) == []


def test_jogador_repetido_no_mesmo_dia_da_erro() -> None:
    with pytest.raises(ValueError, match="duas vezes no dia 1"):
        escolher_melhores([_jogo(1, 20, "PG"), _jogo(1, 20, "PG")], {"PG": 1}, limite=2)


LUGARES = {"PG": 1, "C": 1, "UTIL": 1}


def _cabem(jogos: Sequence[JogoPossivel]) -> bool:
    return all(_cabem_no_dia([j for j in jogos if j.dia == dia]) for dia in {j.dia for j in jogos})


def _cabem_no_dia(jogos: Sequence[JogoPossivel]) -> bool:
    return any(
        all(lugar in jogo.lugares for jogo, lugar in zip(jogos, ordem, strict=True))
        for ordem in permutations(LUGARES, len(jogos))
    )


def _melhor_por_forca_bruta(jogos: Sequence[JogoPossivel], limite: int) -> Decimal:
    return max(
        sum((jogo.pontos for jogo in grupo), Decimal(0))
        for tamanho in range(limite + 1)
        for grupo in combinations(jogos, tamanho)
        if _cabem(grupo)
    )


def test_da_o_mesmo_que_experimentar_todas_as_combinacoes() -> None:
    sorteio = random.Random(2027)  # noqa: S311 (é só para testes)
    for _ in range(100):
        jogos = [
            _jogo(
                numero,
                sorteio.randint(1, 60),
                " ".join(sorteio.sample(list(LUGARES), sorteio.randint(1, 3))),
                sorteio.randint(1, 2),
            )
            for numero in range(8)
        ]
        limite = sorteio.randint(0, 6)

        escolhidos = escolher_melhores(jogos, LUGARES, limite)

        assert len(escolhidos) <= limite
        assert _cabem([e.jogo for e in escolhidos])
        assert all(e.lugar in e.jogo.lugares for e in escolhidos)
        total = sum((e.jogo.pontos for e in escolhidos), Decimal(0))
        assert total == _melhor_por_forca_bruta(jogos, limite)


@pytest.mark.parametrize(
    ("estado", "media", "pontos"),
    [
        ("ACTIVE", 40, [40, 40]),
        ("DAY_TO_DAY", 40, [20, 40]),  # a dúvida só pesa no jogo de hoje
        ("OUT", 40, [0, 0]),
        ("ACTIVE", None, [0, 0]),  # ainda não jogou esta época
    ],
)
def test_pontos_esperados(estado: str, media: int | None, pontos: list[int]) -> None:
    calendario = Calendario(
        date(2026, 10, 20), 5, {1: frozenset({7}), 2: frozenset({7}), 4: frozenset({7})}
    )
    jogador = Jogador(
        id=1,
        nome="Jogador 1",
        posicoes=("PG",),
        poste=False,
        lugares=frozenset({"PG"}),
        estado=estado,
        equipa_nba=7,
        media=None if media is None else Decimal(media),
    )

    # O dia 1 já passou, no dia 3 não há jogo e o dia 5 fica fora da semana.
    jogos = prever_jogos(
        [jogador], calendario, [1, 2, 3, 4], hoje=2, papeis=Papeis({}, calendario, 2)
    )

    assert [jogo.dia for jogo in jogos] == [2, 4]
    assert [jogo.pontos for jogo in jogos] == pontos


def test_quem_ja_esta_a_jogar_fica_onde_esta() -> None:
    # O 2 é melhor, mas o jogo do 1 já começou. O dia 1 conta todo, mesmo a passar o limite.
    jogos = [
        replace(_jogo(1, 10, "UTIL"), fixo=True),
        _jogo(2, 50, "UTIL"),
        _jogo(2, 40, "UTIL", dia=2),
    ]

    um_por_usar = escolher_melhores(jogos, {"UTIL": 1}, limite=1)
    dois_por_usar = escolher_melhores(jogos, {"UTIL": 1}, limite=2)

    assert [(e.jogo.jogador, e.jogo.dia) for e in um_por_usar] == [(1, 1)]
    assert [(e.jogo.jogador, e.jogo.dia) for e in dois_por_usar] == [(1, 1), (2, 2)]
    assert escolher_melhores(jogos, {"UTIL": 1}, limite=0) == []


def test_fixo_que_nao_jogou_ocupa_o_lugar_mas_nao_gasta_um_jogo() -> None:
    jogos = [
        replace(_jogo(1, 0, "UTIL"), fixo=True),
        _jogo(2, 50, "UTIL"),
        _jogo(2, 40, "UTIL", dia=2),
    ]

    escolhidos = escolher_melhores(jogos, {"UTIL": 1}, limite=1)

    assert [(e.jogo.jogador, e.jogo.dia) for e in escolhidos] == [(2, 2)]
