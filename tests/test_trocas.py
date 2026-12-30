import json
from dataclasses import replace
from datetime import UTC, date, datetime
from decimal import Decimal
from pathlib import Path

import pytest

from fantasy_nba.calendario import Calendario
from fantasy_nba.configuracao import ErroConfiguracao
from fantasy_nba.ecra import descrever_trocas
from fantasy_nba.historico import Historico
from fantasy_nba.intocaveis import interpretar_intocaveis, procurar_excecoes
from fantasy_nba.liga import Jogador, JogadorDoPlantel, JogadorLivre
from fantasy_nba.papel import Papeis
from fantasy_nba.registo import guardar_sugestao
from fantasy_nba.trocas import Situacao, Troca, procurar_trocas

# A equipa 1 joga nos dias 1, 2 e 3; a equipa 2 só no dia 3.
CALENDARIO = Calendario(
    date(2026, 12, 28), 3, {1: frozenset({1}), 2: frozenset({1}), 3: frozenset({1, 2})}
)


# Sem histórico, a previsão é a média da época.
SEM_PAPEIS = Papeis({}, CALENDARIO, 1)


def _jogador(numero: int, media: int, equipa_nba: int = 1, poste: bool = False) -> Jogador:
    return Jogador(
        id=numero,
        nome=f"Jogador {numero}",
        posicoes=("C",) if poste else ("PG",),
        poste=poste,
        lugares=frozenset({"UTIL"}),
        estado="ACTIVE",
        equipa_nba=equipa_nba,
        media=Decimal(media),
    )


def _meu(jogador: Jogador, lugar: str = "UTIL") -> JogadorDoPlantel:
    return JogadorDoPlantel(jogador, lugar, largavel=True, bloqueado=False, jogo_comecou=False)


def _livre(jogador: Jogador) -> JogadorLivre:
    return JogadorLivre(jogador, em_espera=False, bloqueado=False)


def _situacao(*plantel: JogadorDoPlantel, por_usar: int = 34, postes: int = 4) -> Situacao:
    return Situacao(
        plantel=plantel,
        calendario=CALENDARIO,
        dias=[1, 2, 3],
        hoje=1,
        por_usar=por_usar,
        lugares={"UTIL": len([m for m in plantel if m.lugar != "IR"]), "IR": 1},
        maximo_postes=postes,
        papeis=SEM_PAPEIS,
    )


def _pares(trocas: list[Troca]) -> list[tuple[int, int | None, Decimal]]:
    return [(t.entra.id, t.sai.id if t.sai else None, t.ganho) for t in trocas]


def test_o_ganho_e_a_diferenca_entre_os_dois_planos() -> None:
    situacao = _situacao(_meu(_jogador(1, 40)), _meu(_jogador(2, 30, equipa_nba=2)))

    trocas = procurar_trocas(situacao, [_livre(_jogador(9, 20))], intocaveis=set())

    # O 2 faz um jogo (30) e o 9 faz três (60). Trocar o 1 (120) só perdia pontos.
    assert _pares(trocas) == [(9, 2, Decimal(30))]
    assert trocas[0].dias_no_cinco == (1, 2, 3)


def test_jogos_que_nao_cabem_no_limite_nao_dao_ganho() -> None:
    situacao = _situacao(_meu(_jogador(1, 40)), _meu(_jogador(2, 30, equipa_nba=2)), por_usar=4)

    # Só cabem 4 jogos: 40+40+40+30. Com o 9 seriam 40+40+40+20.
    assert procurar_trocas(situacao, [_livre(_jogador(9, 20))], intocaveis=set()) == []


def test_nunca_larga_um_intocavel_nem_quem_a_espn_nao_deixa() -> None:
    estrela = replace(_meu(_jogador(2, 1)), largavel=False)
    situacao = _situacao(_meu(_jogador(1, 1)), estrela, _meu(_jogador(3, 5)))

    trocas = procurar_trocas(situacao, [_livre(_jogador(9, 50))], intocaveis={1})

    assert {t.sai.id for t in trocas if t.sai} == {3}


def test_poste_so_entra_por_outro_poste_quando_ja_ha_o_maximo() -> None:
    situacao = _situacao(_meu(_jogador(1, 1)), _meu(_jogador(2, 5, poste=True)), postes=1)

    trocas = procurar_trocas(situacao, [_livre(_jogador(9, 50, poste=True))], intocaveis=set())

    assert {t.sai.id for t in trocas if t.sai} == {2}


@pytest.mark.parametrize("quem", ["entra", "sai"])
def test_depois_do_primeiro_jogo_a_troca_so_conta_amanha(quem: str) -> None:
    meu = replace(_meu(_jogador(1, 10)), bloqueado=quem == "sai")
    livre = replace(_livre(_jogador(9, 30)), bloqueado=quem == "entra")

    (troca,) = procurar_trocas(_situacao(meu), [livre], intocaveis=set())

    # Hoje ainda conta o antigo: ganha 20 em cada um dos outros dois dias.
    assert (troca.desde, troca.ganho, troca.dias_no_cinco) == (2, Decimal(40), (2, 3))


def test_ignora_quem_esta_em_espera_e_nao_larga_quem_esta_no_ir() -> None:
    em_espera = replace(_livre(_jogador(8, 60)), em_espera=True)
    situacao = _situacao(_meu(_jogador(1, 10)), _meu(_jogador(2, 1), "IR"))

    trocas = procurar_trocas(situacao, [em_espera, _livre(_jogador(9, 30))], intocaveis=set())

    assert _pares(trocas) == [(9, 1, Decimal(60))]


def test_com_uma_vaga_nao_e_preciso_largar_ninguem() -> None:
    situacao = replace(_situacao(_meu(_jogador(1, 40))), lugares={"UTIL": 2})

    trocas = procurar_trocas(situacao, [_livre(_jogador(9, 10))], intocaveis=set())

    assert _pares(trocas) == [(9, None, Decimal(30))]
    assert "ninguém, tens uma vaga" in descrever_trocas(trocas, CALENDARIO.data, 3, {}, SEM_PAPEIS)


def test_ecra_avisa_quando_quem_sai_tem_melhor_media() -> None:
    situacao = _situacao(_meu(_jogador(2, 30, equipa_nba=2)))

    texto = descrever_trocas(
        procurar_trocas(situacao, [_livre(_jogador(9, 20))], set()),
        CALENDARIO.data,
        3,
        {},
        SEM_PAPEIS,
    )

    assert "+30.0 pontos" in texto
    assert "segunda 28/12, terça 29/12, quarta 30/12" in texto
    assert "quem sai tem melhor média" in texto
    assert "Fica como estás" in descrever_trocas([], CALENDARIO.data, 3, {}, SEM_PAPEIS)


def test_intocaveis_aceita_comentarios_e_nomes_sem_acentos() -> None:
    plantel = [replace(_jogador(1, 1), nome="Luka Dončić"), replace(_jogador(2, 1), nome="Ja")]

    assert interpretar_intocaveis("# nota\n\n luka  doncic # base\n", plantel) == {1}


def test_nome_errado_nos_intocaveis_da_erro_em_vez_de_ser_ignorado() -> None:
    with pytest.raises(ErroConfiguracao, match="Jogadr 1"):
        interpretar_intocaveis("Jogadr 1", [_jogador(1, 1)])


def test_guarda_cada_sugestao_sem_repetir(tmp_path: Path) -> None:
    ficheiro = tmp_path / "dados" / "sugestoes.jsonl"
    momento = datetime(2026, 12, 28, 18, tzinfo=UTC)
    troca = Troca(_jogador(9, 20), _jogador(2, 30), 1, Decimal("30.123"), (1, 2))

    assert guardar_sugestao(ficheiro, 2027, 11, 70, troca, momento)
    assert not guardar_sugestao(ficheiro, 2027, 11, 70, troca, momento)
    assert guardar_sugestao(ficheiro, 2027, 11, 71, troca, momento)
    assert guardar_sugestao(ficheiro, 2027, 11, 72, None, momento)

    linhas = [json.loads(linha) for linha in ficheiro.read_text(encoding="utf-8").splitlines()]
    assert [(linha["dia"], linha["ganho_esperado"]) for linha in linhas] == [
        (70, "30.12"),
        (71, "30.12"),
        (72, None),
    ]
    assert linhas[0]["entra"] == {"id": 9, "nome": "Jogador 9"}


def _protegido(
    media: int, jogos: int | None, recente: int | None, estado: str = "ACTIVE", lugar: str = "UTIL"
) -> JogadorDoPlantel:
    jogador = replace(
        _jogador(1, media),
        estado=estado,
        jogos_30_dias=jogos,
        media_30_dias=None if recente is None else Decimal(recente),
    )
    return _meu(jogador, lugar)


NO_IR = _meu(_jogador(2, 40), "IR")
HOJE = date(2026, 12, 28)


@pytest.mark.parametrize(
    ("membro", "motivo"),
    [
        (_protegido(40, 8, 33), "média de 33.0"),
        (_protegido(40, 8, 34), None),  # a queda não passa de 15%
        (_protegido(40, 7, 10), None),  # poucos jogos: pode ser azar
        (_protegido(40, None, None), None),  # a ESPN não disse: fica protegido
    ],
)
def test_ma_forma_prolongada_tira_a_protecao(membro: JogadorDoPlantel, motivo: str | None) -> None:
    excecoes = procurar_excecoes([membro, NO_IR], {1, 2}, {"UTIL": 1, "IR": 1}, {}, HOJE)

    assert list(excecoes) == ([1] if motivo else [])
    assert (motivo or "") in excecoes.get(1, "")


@pytest.mark.parametrize(
    ("regresso", "fora_da_epoca", "motivo"),
    [
        (date(2027, 1, 27), False, "só deve voltar a 27/01"),
        (date(2027, 1, 26), False, None),  # menos de 30 dias
        (None, False, None),  # sem data, fica protegido
        (date(2027, 10, 1), True, "próxima época"),
    ],
)
def test_lesao_longa_so_tira_a_protecao_com_o_ir_cheio(
    regresso: date | None, fora_da_epoca: bool, motivo: str | None
) -> None:
    lesionado = _protegido(40, 0, None, "OUT")
    historicos = {1: Historico(1, "Jogador 1", 1, "OUT", regresso, fora_da_epoca, ())}
    lugares = {"UTIL": 1, "IR": 1}

    cheio = procurar_excecoes([lesionado, NO_IR], {1}, lugares, historicos, HOJE)
    assert (motivo or "") in cheio.get(1, "")
    assert bool(cheio) == bool(motivo)
    assert procurar_excecoes([lesionado], {1}, lugares, historicos, HOJE) == {}


def test_ecra_explica_porque_larga_um_intocavel_e_avisa_da_forma() -> None:
    sai = _protegido(20, 8, 15).jogador
    entra = replace(_jogador(9, 30), jogos_30_dias=9, media_30_dias=Decimal(12))
    troca = Troca(entra, sai, 1, Decimal(10), (1,))

    texto = descrever_trocas([troca], CALENDARIO.data, 3, {1: "motivo"}, SEM_PAPEIS)

    assert "Jogador 1 era intocável, mas motivo." in texto
    assert "quem sai está melhor nos últimos 30 dias" in texto
