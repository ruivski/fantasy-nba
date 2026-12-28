"""Único módulo que fala com a ESPN. Só lê, e falha com um erro claro."""

from collections.abc import Sequence

import requests

from fantasy_nba.configuracao import Configuracao
from fantasy_nba.erros import ErroAcesso, ErroLigacao, ErroResposta

URL_BASE = "https://lm-api-reads.fantasy.espn.com/apis/v3/games/fba"
TEMPO_LIMITE = (5, 20)  # segundos: para ligar, para receber dados


def ler_liga(config: Configuracao, vistas: Sequence[str]) -> dict[str, object]:
    """Pede à ESPN as partes da liga indicadas em `vistas`."""
    url = f"{URL_BASE}/seasons/{config.epoca}/segments/0/leagues/{config.id_liga}"
    try:
        resposta = requests.get(
            url,
            params={"view": list(vistas)},
            cookies={"espn_s2": config.espn_s2, "SWID": config.swid},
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
    if dados.get("id") != config.id_liga or dados.get("seasonId") != config.epoca:
        raise ErroResposta("a ESPN devolveu outra liga ou outra época")
    return dados
