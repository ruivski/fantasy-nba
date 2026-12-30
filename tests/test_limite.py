import json
from dataclasses import replace
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any

import pytest

from fantasy_nba.calendario import Calendario
from fantasy_nba.ecra import descrever_limite, escrever_mensagem_do_limite
from fantasy_nba.erros import ErroResposta
from fantasy_nba.liga import Equipa, Jogador, JogadorDoPlantel
from fantasy_nba.limite import ContagemDaEquipa, contar_jogos, interpretar_jogos_usados

HOJE = 10
CALENDARIO = Calendario(date(2026, 10, 20), 20, {HOJE: frozenset({1})})


def _membro(lugar: str, equipa_nba: int = 1, estado: str = "ACTIVE") -> JogadorDoPlantel:
    return JogadorDoPlantel(
        Jogador(1, "Jogador", ("PG",), False, frozenset({"PG"}), estado, equipa_nba, None),
        lugar,
        largavel=True,
        bloqueado=False,
        jogo_comecou=False,
    )


def _contagem(usados: int, hoje: int, fora: int = 0) -> ContagemDaEquipa:
    return ContagemDaEquipa(Equipa(1, "Equipa 1", ()), usados, hoje, fora, limite=34)


def test_conta_so_titulares_com_jogo_hoje() -> None:
    plantel = (
        _membro("PG"),
        _membro("UTIL", estado="DAY_TO_DAY"),  # em dúvida conta: pode jogar
        _membro("C", estado="OUT"),
        _membro("SG", equipa_nba=2),  # a equipa não joga hoje
        _membro("SF", equipa_nba=0),  # sem equipa
        _membro("BE"),
        _membro("IR"),
    )
    equipas = {1: Equipa(1, "Equipa 1", plantel), 2: Equipa(2, "Equipa 2", (_membro("PG"),))}

    contagens = contar_jogos(equipas, {1: 30, 2: 33}, CALENDARIO, HOJE, limite=34)

    # A mais perto do limite aparece primeiro.
    assert [(c.equipa.id, c.usados, c.hoje, c.fora) for c in contagens] == [
        (2, 33, 1, 0),
        (1, 30, 2, 1),
    ]


def test_equipa_sem_confronto_da_erro() -> None:
    with pytest.raises(ErroResposta, match="equipa 1 não aparece"):
        contar_jogos({1: Equipa(1, "Equipa 1", ())}, {}, CALENDARIO, HOJE, limite=34)


@pytest.mark.parametrize(
    ("usados", "hoje", "previstos", "a_mais", "texto"),
    [
        (28, 5, 33, 0, ""),
        (29, 5, 34, 0, "chega ao limite hoje"),
        (32, 5, 37, 3, "PASSA POR 3"),
        # Atingido ontem: os jogos de hoje já não contam.
        (34, 5, 34, 0, "limite já atingido, hoje não conta nada"),
        (36, 5, 36, 2, "limite já atingido, hoje não conta nada"),
    ],
)
def test_situacao_perto_do_limite(
    usados: int, hoje: int, previstos: int, a_mais: int, texto: str
) -> None:
    contagem = _contagem(usados, hoje)

    assert (contagem.previstos, contagem.a_mais) == (previstos, a_mais)
    linha = descrever_limite([contagem], 11, 34).splitlines()[2]
    assert linha.endswith(texto or str(previstos))


def test_mostra_os_titulares_dados_como_fora() -> None:
    linha = descrever_limite([replace(_contagem(32, 5), fora=1)], 11, 34).splitlines()[2]

    assert linha.endswith("PASSA POR 3, 1 fora")


def test_jogos_usados_nao_incluem_os_de_hoje() -> None:
    ficheiro = Path(__file__).parent / "dados" / "semana.json"
    semana: Any = json.loads(ficheiro.read_text(encoding="utf-8"))

    # Ao vivo são 28 e 29: a diferença são os jogos desse dia.
    assert interpretar_jogos_usados(semana, 10) == {1: 22, 2: 23}
    # Um confronto por começar ainda não tem contagem.
    assert interpretar_jogos_usados(semana, 15) == {1: 0, 2: 0}


MOMENTO = datetime(2026, 12, 28, 18, 5, tzinfo=UTC)


def test_mensagem_so_fala_de_quem_vai_passar() -> None:
    contagens = [
        replace(_contagem(36, 4), equipa=Equipa(4, "Equipa 4", ())),  # passou ontem
        replace(_contagem(32, 5), equipa=Equipa(3, "Equipa 3", ())),
        _contagem(29, 5),  # chega ao limite, mas não passa
    ]

    assert escrever_mensagem_do_limite(contagens, 11, 34, MOMENTO) == (
        "⚠️ *Limite de jogos*: confronto 11, máximo de 34\n"
        "- Equipa 3: 32 usados + 5 titulares hoje = 37. *Passa por 3*\n"
        "Visto às 18:05, a contar com quem está em dúvida. O cinco ainda pode mudar."
    )


def test_sem_ninguem_em_risco_nao_ha_mensagem() -> None:
    assert escrever_mensagem_do_limite([_contagem(29, 5)], 11, 34, MOMENTO) is None
