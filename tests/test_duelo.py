from collections import Counter
from collections.abc import Mapping
from datetime import date, timedelta
from decimal import Decimal

import pytest

from fantasy_nba.calendario import Calendario
from fantasy_nba.duelo import Duelo, LadoDoDuelo, escrever_duelo, prever_lado, titulares_fora
from fantasy_nba.liga import Jogador, JogadorDoPlantel
from fantasy_nba.melhores import JogoEscolhido, JogoPossivel


def _lado(feitos: int, esperados: int, jogos: Mapping[int, int]) -> LadoDoDuelo:
    return LadoDoDuelo(Decimal(feitos), Decimal(esperados), Counter(jogos))


def _duelo(meu: LadoDoDuelo, dele: LadoDoDuelo, dias: int = 3) -> Duelo:
    return Duelo(meu, dele, tuple(range(1, dias + 1)), ())


def _data(dia: int) -> date:
    return date(2026, 12, 27) + timedelta(days=dia)  # o dia 1 é uma segunda-feira


def test_soma_o_que_esta_feito_ao_que_se_espera() -> None:
    escolhidos = [
        JogoEscolhido(JogoPossivel(n, "", dia, frozenset(), Decimal(pontos)), "UTIL")
        for n, dia, pontos in [(1, 1, 20), (2, 1, 30), (1, 3, 25)]
    ]

    lado = prever_lado(Decimal(100), escolhidos)

    assert lado.total == 175
    assert lado.jogos_por_dia == {1: 2, 3: 1}
    # Sem jogos por usar, fica o que já está feito.
    assert prever_lado(Decimal(100), []).total == 100


@pytest.mark.parametrize(
    ("diferenca", "dias", "aberto"),
    [
        (60, 3, True),
        (61, 3, False),
        (-61, 3, False),
        (61, 7, True),  # a mesma vantagem vale menos no início da semana
        (500, 8, True),  # nunca medimos semanas tão longas
    ],
)
def test_so_ha_vantagem_clara_acima_do_erro_tipico(diferenca: int, dias: int, aberto: bool) -> None:
    duelo = _duelo(_lado(1000 + diferenca, 0, {}), _lado(1000, 0, {}), dias)

    assert duelo.em_aberto is aberto
    assert ("em aberto" in escrever_duelo(duelo, _data)) is aberto


def test_melhor_dia_ignora_hoje_e_vantagens_pequenas() -> None:
    dele = _lado(0, 0, {1: 1, 2: 4, 3: 2})

    assert _duelo(_lado(0, 0, {1: 9, 2: 5, 3: 5}), dele).melhor_dia == 3
    assert _duelo(_lado(0, 0, {1: 9, 2: 5, 3: 3}), dele).melhor_dia is None
    # No último dia já não há dias pela frente.
    assert _duelo(_lado(0, 0, {1: 9}), dele, dias=1).melhor_dia is None


def test_texto_do_duelo() -> None:
    a_perder = _duelo(_lado(300, 200, {1: 4, 3: 5}), _lado(300, 280, {1: 6, 3: 2}))

    texto = escrever_duelo(a_perder, _data)

    assert "80 pontos atrás" in texto
    assert "Tu 500, adversário 580. Jogos que faltam: 9 teus, 8 dele." in texto
    assert "É mais do que o erro médio nesta altura da semana, que é de 60." in texto
    assert "O teu melhor dia é quarta: 5 jogos teus, 2 dele." in texto
    assert "Titulares dele fora" not in texto


def test_a_diferenca_bate_certo_com_os_totais_mostrados() -> None:
    meu = LadoDoDuelo(Decimal("1174.4"), Decimal(0), Counter())
    dele = LadoDoDuelo(Decimal("1165.6"), Decimal(0), Counter())

    texto = escrever_duelo(_duelo(meu, dele), _data)

    assert "8 pontos à frente" in texto
    assert "Tu 1174, adversário 1166" in texto


def test_so_conta_titulares_fora_que_tinham_jogo() -> None:
    def membro(numero: int, lugar: str, estado: str, equipa: int = 7) -> JogadorDoPlantel:
        nome = f"Jogador {numero}"
        jogador = Jogador(numero, nome, ("PG",), False, frozenset({"UTIL"}), estado, equipa, None)
        return JogadorDoPlantel(jogador, lugar, True, False, False)

    plantel = [
        membro(1, "UTIL", "OUT"),
        membro(2, "BE", "OUT"),
        membro(3, "UTIL", "ACTIVE"),
        membro(4, "UTIL", "OUT", equipa=8),  # não joga mais esta semana
    ]
    calendario = Calendario(_data(1), 3, {1: frozenset({8}), 3: frozenset({7})})

    assert titulares_fora(plantel, calendario, [2, 3]) == ("Jogador 1",)
