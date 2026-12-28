"""Único módulo que fala com a ESPN. Só lê, e falha com um erro claro."""

import json
from collections.abc import Mapping, Sequence

import requests

from fantasy_nba.configuracao import Configuracao
from fantasy_nba.erros import ErroAcesso, ErroLigacao, ErroResposta

URL_BASE = "https://lm-api-reads.fantasy.espn.com/apis/v3/games/fba"
DIAS_DA_EPOCA = 200  # chega para pedir todos os jogos
TEMPO_LIMITE = (5, 20)  # segundos: para ligar, para receber dados


def ler_liga(config: Configuracao, vistas: Sequence[str]) -> dict[str, object]:
    """Pede à ESPN as partes da liga indicadas em `vistas`."""
    dados = _pedir_a_liga(config, {"view": list(vistas)})
    _confirmar_liga(config, dados)
    return dados


def ler_planteis_do_dia(config: Configuracao, confronto: int, dia: int) -> dict[str, object]:
    """Pede o plantel de todas as equipas num dia passado, com o lugar que cada um ocupava."""
    filtro = {"schedule": {"filterMatchupPeriodIds": {"value": [confronto]}}}
    dados = _pedir_a_liga(
        config,
        {"view": ["mMatchupScore", "mScoreboard"], "scoringPeriodId": dia},
        {"x-fantasy-filter": json.dumps(filtro)},
    )
    _confirmar_liga(config, dados)
    if dados.get("scoringPeriodId") != dia:
        raise ErroResposta(f"pedimos o dia {dia} e a ESPN devolveu outro")
    return dados


def ler_livres(config: Configuracao, dia: int, quantos: int) -> dict[str, object]:
    """Pede os jogadores sem equipa na liga, dos mais usados para os menos usados na ESPN."""
    filtro = {
        "players": {
            "filterStatus": {"value": ["FREEAGENT", "WAIVERS"]},
            "limit": quantos,
            "sortPercOwned": {"sortPriority": 1, "sortAsc": False},
        }
    }
    return _pedir_a_liga(
        config,
        {"view": "kona_player_info", "scoringPeriodId": dia},
        {"x-fantasy-filter": json.dumps(filtro)},
    )


def ler_calendario(epoca: int) -> dict[str, object]:
    """Pede o calendário da NBA. É público, por isso não enviamos os cookies."""
    return _pedir(f"{URL_BASE}/seasons/{epoca}", {"view": "proTeamSchedules_wl"}, {}, {})


def ler_historicos(epoca: int, desde: int, quantos: int) -> dict[str, object]:
    """Pede um bloco de jogadores da NBA, do mais usado para o menos, com os jogos da época.

    Também é público: usa as definições gerais da ESPN e não a nossa liga.
    """
    filtro = {
        "players": {
            "limit": quantos,
            "offset": desde,
            "sortPercOwned": {"sortPriority": 1, "sortAsc": False},
            "filterStatsForTopScoringPeriodIds": {"value": DIAS_DA_EPOCA, "additionalValue": []},
        }
    }
    return _pedir(
        f"{URL_BASE}/seasons/{epoca}/segments/0/leaguedefaults/1",
        {"view": "kona_playercard"},
        {"x-fantasy-filter": json.dumps(filtro)},
        {},
    )


def _confirmar_liga(config: Configuracao, dados: dict[str, object]) -> None:
    if dados.get("id") != config.id_liga or dados.get("seasonId") != config.epoca:
        raise ErroResposta("a ESPN devolveu outra liga ou outra época")


def _pedir_a_liga(
    config: Configuracao,
    parametros: Mapping[str, str | int | list[str]],
    cabecalhos: Mapping[str, str] | None = None,
) -> dict[str, object]:
    return _pedir(
        f"{URL_BASE}/seasons/{config.epoca}/segments/0/leagues/{config.id_liga}",
        parametros,
        cabecalhos or {},
        {"espn_s2": config.espn_s2, "SWID": config.swid},
    )


def _pedir(
    url: str,
    parametros: Mapping[str, str | int | list[str]],
    cabecalhos: Mapping[str, str],
    cookies: Mapping[str, str],
) -> dict[str, object]:
    try:
        resposta = requests.get(
            url,
            params=dict(parametros),
            headers=dict(cabecalhos),
            cookies=dict(cookies),
            timeout=TEMPO_LIMITE,
            # Um redirecionamento podia levar os cookies para outro endereço.
            allow_redirects=False,
        )
    except requests.Timeout:
        raise ErroLigacao("a ESPN não respondeu a tempo") from None
    except requests.RequestException as erro:
        # Só o tipo: o texto original pode incluir o endereço com o ID da liga.
        raise ErroLigacao(f"falhou a ligação à ESPN ({type(erro).__name__})") from None

    estado = resposta.status_code
    if estado in (401, 403):
        raise ErroAcesso("a ESPN recusou o acesso: os cookies estão errados ou expiraram")
    if estado == 404:
        raise ErroResposta("liga não encontrada: confirma ESPN_LEAGUE_ID e ESPN_SEASON")
    if estado != 200:
        raise ErroResposta(f"a ESPN devolveu o código HTTP {estado}")

    try:
        dados = resposta.json()
    except requests.JSONDecodeError:
        raise ErroResposta("a ESPN não devolveu JSON") from None
    if not isinstance(dados, dict):
        raise ErroResposta("a resposta da ESPN não tem o formato esperado")
    return dados
