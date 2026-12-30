from dataclasses import replace
from datetime import date
from decimal import Decimal

import pytest
import requests

from fantasy_nba.aviso import CincoDeHoje, comparar_cinco, escrever_aviso
from fantasy_nba.calendario import Calendario
from fantasy_nba.configuracao import ErroConfiguracao
from fantasy_nba.discord import ErroEnvio, enviar, validar_webhook
from fantasy_nba.liga import Jogador, JogadorDoPlantel
from fantasy_nba.melhores import JogoPossivel, escolher_melhores
from fantasy_nba.papel import Papeis
from fantasy_nba.previsao import prever_plantel
from fantasy_nba.trocas import Troca

HOJE = 1
SEM_PAPEIS = Papeis({}, Calendario(date(2026, 12, 28), 3, {}), HOJE)
WEBHOOK = "https://discord.com/api/webhooks/1/falso"


def _membro(numero: int, lugar: str) -> JogadorDoPlantel:
    jogador = Jogador(
        id=numero,
        nome=f"Jogador {numero}",
        posicoes=("PG",),
        poste=False,
        lugares=frozenset({"UTIL"}),
        estado="ACTIVE",
        equipa_nba=1,
        media=Decimal(20),
    )
    return JogadorDoPlantel(jogador, lugar, largavel=True, bloqueado=False, jogo_comecou=False)


def _jogo(numero: int, pontos: int, dia: int = HOJE) -> JogoPossivel:
    return JogoPossivel(numero, f"Jogador {numero}", dia, frozenset({"UTIL"}), Decimal(pontos))


def _troca(ganho: str) -> Troca:
    return Troca(
        _membro(9, "BE").jogador, _membro(1, "UTIL").jogador, HOJE, Decimal(ganho), (HOJE,)
    )


def _aviso(
    ganho: str | None = None, limite: str | None = None, primeiro_dia: bool = False
) -> str | None:
    melhor = _troca(ganho) if ganho else None
    return escrever_aviso(melhor, {}, SEM_PAPEIS, None, limite, primeiro_dia)


def test_avisa_quando_ha_alguem_melhor_no_banco() -> None:
    plantel = [_membro(1, "UTIL"), _membro(2, "BE")]
    jogos = [_jogo(1, 20), _jogo(2, 30), _jogo(1, 50, dia=2)]
    escolhidos = escolher_melhores(jogos, {"UTIL": 1}, 5)

    cinco = comparar_cinco(plantel, jogos, escolhidos, HOJE)

    assert cinco is not None
    assert cinco.ganho == 10
    assert [jogador.id for jogador in cinco.saem] == [1]
    texto = escrever_aviso(None, {}, SEM_PAPEIS, cinco, None, False)
    assert texto is not None
    assert "UTIL: Jogador 2 ← está no banco" in texto
    assert "Para o banco: Jogador 1" in texto


@pytest.mark.parametrize(
    ("lugar_do_2", "pontos_do_2"),
    [
        ("UTIL", 30),  # já é titular
        ("BE", 22),  # ganho pequeno demais
    ],
)
def test_nao_incomoda_por_mudancas_que_nao_valem_a_pena(lugar_do_2: str, pontos_do_2: int) -> None:
    outro = "BE" if lugar_do_2 == "UTIL" else "UTIL"
    plantel = [_membro(1, outro), _membro(2, lugar_do_2)]
    jogos = [_jogo(1, 20), _jogo(2, pontos_do_2)]
    escolhidos = escolher_melhores(jogos, {"UTIL": 1}, 5)

    assert comparar_cinco(plantel, jogos, escolhidos, HOJE) is None


@pytest.mark.parametrize("quem", ["titular", "banco"])
def test_nao_manda_mudar_quem_ja_comecou_a_jogar(quem: str) -> None:
    # Aconteceu a 30/12/2026: o aviso das 3h25 pôs no cinco um jogador com o jogo já acabado.
    calendario = Calendario(date(2026, 12, 28), 3, {HOJE: frozenset({1})})
    fraco, bom = _membro(1, "UTIL"), _membro(2, "BE")
    bom = replace(bom, jogador=replace(bom.jogador, media=Decimal(50)))

    def cinco(plantel: list[JogadorDoPlantel]) -> CincoDeHoje | None:
        papeis = Papeis({}, calendario, HOJE)
        jogos = prever_plantel(plantel, calendario, [HOJE], HOJE, papeis)
        return comparar_cinco(plantel, jogos, escolher_melhores(jogos, {"UTIL": 1}, 5), HOJE)

    assert cinco([fraco, bom]) is not None
    if quem == "titular":
        fraco = replace(fraco, jogo_comecou=True)
    else:
        bom = replace(bom, jogo_comecou=True)
    assert cinco([fraco, bom]) is None


def test_ainda_muda_os_lugares_de_quem_nao_comecou() -> None:
    calendario = Calendario(date(2026, 12, 28), 3, {HOJE: frozenset({1})})
    lesionado = _membro(1, "UTIL")
    lesionado = replace(
        lesionado, jogador=replace(lesionado.jogador, estado="OUT"), jogo_comecou=True
    )
    fraco, bom = _membro(2, "UTIL"), _membro(3, "BE")
    bom = replace(bom, jogador=replace(bom.jogador, media=Decimal(50)))
    plantel = [lesionado, fraco, bom]
    jogos = prever_plantel(plantel, calendario, [HOJE], HOJE, Papeis({}, calendario, HOJE))

    cinco = comparar_cinco(plantel, jogos, escolher_melhores(jogos, {"UTIL": 2}, 5), HOJE)

    # O lesionado já não pode sair do lugar, por isso não vale a pena falar dele.
    assert cinco is not None
    assert cinco.entram == {3}
    assert [jogador.id for jogador in cinco.saem] == [2]


def test_so_ha_mensagem_quando_ha_algo_a_fazer() -> None:
    assert _aviso() is None
    assert _aviso(ganho="4.9") is None
    assert "+5.0 pontos" in (_aviso(ganho="5") or "")
    # Uma vez por semana diz que está a funcionar.
    assert "Está tudo a funcionar" in (_aviso(primeiro_dia=True) or "")
    assert "Está tudo a funcionar" not in (_aviso(ganho="9", primeiro_dia=True) or "")


def test_o_olheiro_vem_depois_do_que_ha_a_fazer(monkeypatch: pytest.MonkeyPatch) -> None:
    def aviso(ganho: str) -> str | None:
        return escrever_aviso(
            _troca(ganho), {}, SEM_PAPEIS, None, None, False, ["título", "linha 1", "l 2"]
        )

    com_troca, sem_nada = aviso("9") or "", aviso("1") or ""
    assert com_troca.index("**Troca") < com_troca.index("**título**")
    assert com_troca.endswith("\nlinha 1\nl 2")
    assert sem_nada.startswith("Hoje não tens nada a fazer.")

    monkeypatch.setattr("fantasy_nba.aviso.OLHEIRO_TODOS_OS_DIAS", False)
    assert aviso("1") is None
    assert "linha 1" in (aviso("9") or "")


def test_o_duelo_nao_cria_mensagens_e_vem_antes_do_olheiro() -> None:
    def aviso(ganho: str, olheiro: list[str]) -> str | None:
        return escrever_aviso(
            _troca(ganho), {}, SEM_PAPEIS, None, None, False, olheiro, duelo="**Duelo**"
        )

    assert aviso("1", []) is None
    texto = aviso("9", ["título", "linha 1"]) or ""
    assert texto.index("**Troca") < texto.index("**Duelo") < texto.index("**título")


def test_mensagem_longa_corta_o_olheiro_e_nunca_as_acoes() -> None:
    limite = "x" * 1700
    linhas = ["título", "🔥" * 60, "🧊" * 60]  # cada emoji conta por dois no Discord

    texto = escrever_aviso(_troca("9"), {}, SEM_PAPEIS, None, limite, False, linhas) or ""

    assert "**Troca" in texto
    assert limite in texto
    assert linhas[1] in texto
    assert linhas[2] not in texto


def test_junta_tudo_numa_so_mensagem() -> None:
    texto = _aviso(ganho="9", limite="⚠️ *Limite de jogos*") or ""

    assert "entra Jogador 9, sai Jogador 1" in texto
    # Em bloco de código, para copiar tal como está.
    assert "```\n⚠️ *Limite de jogos*\n```" in texto


class _Resposta:
    def __init__(self, estado: int) -> None:
        self.status_code = estado


def test_envia_sem_chamar_ninguem_e_corta_textos_longos(monkeypatch: pytest.MonkeyPatch) -> None:
    pedidos: list[dict[str, object]] = []

    def publicar(endereco: str, **opcoes: object) -> _Resposta:
        pedidos.append({"endereco": endereco, **opcoes})
        return _Resposta(204)

    monkeypatch.setattr(requests, "post", publicar)

    enviar(WEBHOOK, "a" * 3000)

    corpo = pedidos[0]["json"]
    assert isinstance(corpo, dict)
    assert len(corpo["content"]) == 2000
    assert corpo["allowed_mentions"] == {"parse": []}
    assert pedidos[0]["allow_redirects"] is False


def test_erros_do_discord_nunca_mostram_o_endereco(monkeypatch: pytest.MonkeyPatch) -> None:
    def falhar(*_: object, **__: object) -> None:
        raise requests.ConnectionError(WEBHOOK)

    monkeypatch.setattr(requests, "post", falhar)
    with pytest.raises(ErroEnvio) as erro:
        enviar(WEBHOOK, "olá")
    assert "falso" not in str(erro.value)

    monkeypatch.setattr(requests, "post", lambda *_, **__: _Resposta(404))
    with pytest.raises(ErroEnvio, match="404"):
        enviar(WEBHOOK, "olá")


def test_webhook_em_falta_ou_de_outro_sitio_da_erro() -> None:
    assert validar_webhook(f" {WEBHOOK} ") == WEBHOOK
    with pytest.raises(ErroConfiguracao, match="em falta"):
        validar_webhook(None)
    with pytest.raises(ErroConfiguracao, match="começar por") as erro:
        validar_webhook("https://exemplo.pt/segredo")
    assert "segredo" not in str(erro.value)
