import json

import pytest
import requests

from fantasy_nba.configuracao import Configuracao
from fantasy_nba.erros import ErroAcesso, ErroESPN, ErroLigacao, ErroResposta
from fantasy_nba.espn import (
    ler_calendario,
    ler_historicos,
    ler_liga,
    ler_livres,
    ler_planteis_do_dia,
)

CONFIG = Configuracao(id_liga=987654, epoca=2027, espn_s2="s2-falso", swid="{swid-falso}")


def _responder(monkeypatch: pytest.MonkeyPatch, estado: int, corpo: str) -> dict[str, object]:
    pedido: dict[str, object] = {}

    def falso_get(url: str, **opcoes: object) -> requests.Response:
        pedido.update(opcoes, url=url)
        resposta = requests.Response()
        resposta.status_code = estado
        resposta._content = corpo.encode()
        return resposta

    monkeypatch.setattr(requests, "get", falso_get)
    return pedido


def test_devolve_os_dados_da_liga_pedida(monkeypatch: pytest.MonkeyPatch) -> None:
    corpo = {"id": 987654, "seasonId": 2027, "settings": {}}
    pedido = _responder(monkeypatch, 200, json.dumps(corpo))

    assert ler_liga(CONFIG, ["mSettings"]) == corpo
    assert pedido["params"] == {"view": ["mSettings"]}
    assert pedido["timeout"]
    assert pedido["allow_redirects"] is False


@pytest.mark.parametrize(
    ("estado", "corpo", "tipo"),
    [
        (401, "{}", ErroAcesso),
        (403, "{}", ErroAcesso),
        (404, "{}", ErroResposta),
        (302, "", ErroResposta),
        (500, "", ErroResposta),
        (200, "<html>", ErroResposta),
        (200, "[]", ErroResposta),
        (200, '{"id": 1, "seasonId": 2027}', ErroResposta),
    ],
)
def test_resposta_ma_da_erro_claro(
    monkeypatch: pytest.MonkeyPatch, estado: int, corpo: str, tipo: type[ErroESPN]
) -> None:
    _responder(monkeypatch, estado, corpo)

    with pytest.raises(tipo):
        ler_liga(CONFIG, ["mSettings"])


@pytest.mark.parametrize("falha", [requests.Timeout, requests.ConnectionError])
def test_falha_de_rede_nao_mostra_dados_privados(
    monkeypatch: pytest.MonkeyPatch, falha: type[requests.RequestException]
) -> None:
    def falso_get(*_: object, **__: object) -> None:
        raise falha("url com 987654 e s2-falso")

    monkeypatch.setattr(requests, "get", falso_get)

    with pytest.raises(ErroLigacao) as erro:
        ler_liga(CONFIG, ["mSettings"])
    assert "987654" not in str(erro.value)
    assert "falso" not in str(erro.value)


def test_livres_pede_so_jogadores_sem_equipa(monkeypatch: pytest.MonkeyPatch) -> None:
    pedido = _responder(monkeypatch, 200, '{"players": []}')

    assert ler_livres(CONFIG, dia=69, quantos=100) == {"players": []}
    cabecalhos = pedido["headers"]
    assert isinstance(cabecalhos, dict)
    filtro = json.loads(cabecalhos["x-fantasy-filter"])["players"]
    assert filtro["filterStatus"] == {"value": ["FREEAGENT", "WAIVERS"]}
    assert filtro["limit"] == 100
    assert pedido["params"] == {"view": "kona_player_info", "scoringPeriodId": 69}


def test_dia_diferente_do_pedido_da_erro(monkeypatch: pytest.MonkeyPatch) -> None:
    corpo = {"id": 987654, "seasonId": 2027, "scoringPeriodId": 8}
    _responder(monkeypatch, 200, json.dumps(corpo))

    assert ler_planteis_do_dia(CONFIG, confronto=2, dia=8) == corpo
    with pytest.raises(ErroResposta, match="pedimos o dia 7"):
        ler_planteis_do_dia(CONFIG, confronto=2, dia=7)


def test_calendario_nao_envia_os_cookies(monkeypatch: pytest.MonkeyPatch) -> None:
    pedido = _responder(monkeypatch, 200, '{"settings": {}}')

    ler_calendario(2027)

    assert pedido["cookies"] == {}
    assert str(pedido["url"]).endswith("/seasons/2027")


def test_historicos_sao_pedidos_sem_cookies_nem_a_nossa_liga(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    pedido = _responder(monkeypatch, 200, '{"players": []}')

    ler_historicos(2027, 50, 50)

    assert pedido["cookies"] == {}
    assert str(pedido["url"]).endswith("/seasons/2027/segments/0/leaguedefaults/1")
