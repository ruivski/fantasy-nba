"""Envia mensagens para um canal do Discord por webhook. Quem tem o endereço pode escrever lá."""

import requests

from fantasy_nba.configuracao import ErroConfiguracao

INICIO_DO_ENDERECO = "https://discord.com/api/webhooks/"
TAMANHO_MAXIMO = 2000
TEMPO_LIMITE = (5, 20)


class ErroEnvio(Exception):
    """A mensagem não chegou ao Discord. O texto nunca inclui o endereço."""


def validar_webhook(endereco: str | None) -> str:
    limpo = (endereco or "").strip()
    if not limpo:
        raise ErroConfiguracao("DISCORD_WEBHOOK está em falta")
    # Um engano aqui enviava os avisos para outro sítio.
    if not limpo.startswith(INICIO_DO_ENDERECO):
        raise ErroConfiguracao(f"DISCORD_WEBHOOK tem de começar por {INICIO_DO_ENDERECO}")
    return limpo


def enviar(webhook: str, texto: str) -> None:
    if len(texto) > TAMANHO_MAXIMO:
        texto = texto[: TAMANHO_MAXIMO - 1] + "…"
    try:
        resposta = requests.post(
            webhook,
            # Um nome com "@everyone" não pode chamar ninguém.
            json={"content": texto, "allowed_mentions": {"parse": []}},
            timeout=TEMPO_LIMITE,
            allow_redirects=False,
        )
    except requests.RequestException as erro:
        raise ErroEnvio(f"falhou a ligação ao Discord ({type(erro).__name__})") from None
    if resposta.status_code not in (200, 204):
        raise ErroEnvio(f"o Discord devolveu o código HTTP {resposta.status_code}")
