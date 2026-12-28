"""Comandos do terminal."""

import sys
from pathlib import Path

from dotenv import dotenv_values

from fantasy_nba.configuracao import ErroConfiguracao, criar_configuracao


def main() -> int:
    """Confirma que o .env está bem preenchido, sem mostrar valores."""
    caminho = Path(".env")
    if not caminho.is_file():
        print("Erro: não há .env nesta pasta. Copia o .env.example.", file=sys.stderr)
        return 1
    try:
        # interpolate=False: um "$" dentro de um cookie tem de ficar como está.
        criar_configuracao(dotenv_values(caminho, interpolate=False))
    except ErroConfiguracao as erro:
        print(f"Erro no .env: {erro}", file=sys.stderr)
        return 1
    print("Configuração completa. Ainda não foi testada na ESPN.")
    return 0
