"""Comandos do terminal."""

import argparse
import sys
from pathlib import Path

from dotenv import dotenv_values

from fantasy_nba.configuracao import Configuracao, ErroConfiguracao, criar_configuracao
from fantasy_nba.erros import ErroESPN
from fantasy_nba.espn import ler_liga
from fantasy_nba.regras import REGRAS_ESPERADAS, Regras, comparar_regras, interpretar_regras


def main(argumentos: list[str] | None = None) -> int:
    analisador = argparse.ArgumentParser(prog="fantasy")
    analisador.add_argument(
        "comando",
        nargs="?",
        default="config",
        choices=["config", "regras"],
        help="config: valida o .env; regras: compara as regras da liga com as esperadas",
    )
    comando = analisador.parse_args(argumentos).comando
    try:
        config = _carregar_configuracao(Path(".env"))
        if comando == "regras":
            return _mostrar_regras(config)
    except ErroConfiguracao as erro:
        print(f"Erro no .env: {erro}", file=sys.stderr)
        return 1
    except ErroESPN as erro:
        print(f"Erro na ESPN: {erro}", file=sys.stderr)
        return 1
    print("Configuração completa. Ainda não foi testada na ESPN.")
    return 0


def _carregar_configuracao(caminho: Path) -> Configuracao:
    if not caminho.is_file():
        raise ErroConfiguracao("não há .env nesta pasta. Copia o .env.example.")
    # interpolate=False: um "$" dentro de um cookie tem de ficar como está.
    return criar_configuracao(dotenv_values(caminho, interpolate=False))


def _mostrar_regras(config: Configuracao) -> int:
    regras = interpretar_regras(ler_liga(config, ["mSettings"]))
    print(_descrever(regras))
    diferencas = comparar_regras(REGRAS_ESPERADAS, regras)
    if diferencas:
        print("\nAs regras da ESPN não são as esperadas:", file=sys.stderr)
        for diferenca in diferencas:
            print(f"- {diferenca}", file=sys.stderr)
        return 1
    print("\nTudo igual às regras copiadas da página da liga.")
    return 0


def _descrever(regras: Regras) -> str:
    pontos = sorted(regras.pontos.items(), key=lambda par: par[1], reverse=True)
    linhas = [
        f"Formato: {regras.formato}, {regras.equipas} equipas",
        "Lugares: " + ", ".join(f"{total} {nome}" for nome, total in regras.lugares.items()),
        f"Limites por semana: {regras.jogos_por_semana} jogos, "
        f"{regras.contratacoes_por_semana} contratações",
        f"Máximo de postes: {regras.maximo_postes}",
        "Pontos:",
        *(f"  {nome:<5}{valor:>6}" for nome, valor in pontos),
    ]
    return "\n".join(linhas)
