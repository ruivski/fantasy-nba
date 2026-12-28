"""Comandos do terminal."""

import argparse
import io
import sys
from datetime import datetime
from pathlib import Path

from dotenv import dotenv_values

from fantasy_nba.configuracao import Configuracao, ErroConfiguracao, criar_configuracao
from fantasy_nba.ecra import (
    descrever_confronto,
    descrever_equipa,
    descrever_leitura,
    descrever_livres,
    descrever_regras,
)
from fantasy_nba.erros import ErroESPN
from fantasy_nba.espn import ler_liga, ler_livres
from fantasy_nba.liga import (
    encontrar_minha_equipa,
    interpretar_confronto,
    interpretar_dia,
    interpretar_equipas,
    interpretar_livres,
)
from fantasy_nba.regras import REGRAS_ESPERADAS, comparar_regras, interpretar_regras

LIVRES_A_PEDIR = 100
LIVRES_A_MOSTRAR = 15


def main(argumentos: list[str] | None = None) -> int:
    analisador = argparse.ArgumentParser(prog="fantasy")
    analisador.add_argument(
        "comando",
        nargs="?",
        default="config",
        choices=["config", "regras", "semana"],
        help="config: valida o .env; regras: compara as regras da liga com as esperadas; "
        "semana: mostra o confronto, a minha equipa e os jogadores livres",
    )
    # Um emoji no nome de uma equipa não pode parar o programa.
    if isinstance(sys.stdout, io.TextIOWrapper):
        sys.stdout.reconfigure(errors="replace")
    comando = analisador.parse_args(argumentos).comando
    try:
        config = _carregar_configuracao(Path(".env"))
        if comando == "regras":
            return _mostrar_regras(config)
        if comando == "semana":
            return _mostrar_semana(config)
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
    print(descrever_regras(regras))
    diferencas = comparar_regras(REGRAS_ESPERADAS, regras)
    if diferencas:
        print("\nAs regras da ESPN não são as esperadas:", file=sys.stderr)
        for diferenca in diferencas:
            print(f"- {diferenca}", file=sys.stderr)
        return 1
    print("\nTudo igual às regras copiadas da página da liga.")
    return 0


def _mostrar_semana(config: Configuracao) -> int:
    liga = ler_liga(config, ["mTeam", "mRoster", "mMatchupScore"])
    momento = datetime.now().astimezone()
    dia = interpretar_dia(liga)
    equipas = interpretar_equipas(liga, config.epoca)
    minha = encontrar_minha_equipa(liga, config.swid)
    confronto = interpretar_confronto(liga, equipas, minha)
    livres = interpretar_livres(ler_livres(config, dia, LIVRES_A_PEDIR), config.epoca)
    partes = [
        descrever_confronto(confronto),
        descrever_equipa(equipas[minha]),
        descrever_livres(livres, LIVRES_A_MOSTRAR),
        descrever_leitura(dia, momento),
    ]
    print("\n\n".join(partes))
    return 0
