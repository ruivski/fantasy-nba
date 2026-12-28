"""Guarda cada sugestão, para mais tarde comparar com o que aconteceu mesmo."""

import json
from datetime import datetime
from pathlib import Path

from fantasy_nba.liga import Jogador
from fantasy_nba.previsao import VERSAO
from fantasy_nba.trocas import Troca


def guardar_sugestao(
    caminho: Path, epoca: int, confronto: int, dia: int, melhor: Troca | None, momento: datetime
) -> bool:
    """Acrescenta uma linha JSON. Não repete a última, se for a mesma sugestão no mesmo dia.

    Os dias sem sugestão também ficam, para a avaliação não olhar só para os casos bons.
    """
    chave = {
        "epoca": epoca,
        "confronto": confronto,
        "dia": dia,
        "entra": _descrever(melhor.entra) if melhor else None,
        "sai": _descrever(melhor.sai) if melhor and melhor.sai else None,
        "desde": melhor.desde if melhor else None,
    }
    if caminho.is_file():
        linhas = caminho.read_text(encoding="utf-8").splitlines()
        if linhas:
            ultima = json.loads(linhas[-1])
            if all(ultima.get(nome) == valor for nome, valor in chave.items()):
                return False
    linha = {
        **chave,
        "ganho_esperado": str(round(melhor.ganho, 2)) if melhor else None,
        "dias_no_cinco": list(melhor.dias_no_cinco) if melhor else [],
        "previsao": VERSAO,
        "momento": momento.isoformat(timespec="seconds"),
    }
    caminho.parent.mkdir(exist_ok=True)
    with caminho.open("a", encoding="utf-8", newline="\n") as ficheiro:
        ficheiro.write(json.dumps(linha, ensure_ascii=False) + "\n")
    return True


def _descrever(jogador: Jogador) -> dict[str, int | str]:
    return {"id": jogador.id, "nome": jogador.nome}
