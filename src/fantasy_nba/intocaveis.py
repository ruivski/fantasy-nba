"""Lista de jogadores que nunca se largam. Lê o texto; quem abre o ficheiro é o cli."""

import unicodedata
from collections.abc import Sequence

from fantasy_nba.configuracao import ErroConfiguracao
from fantasy_nba.liga import Jogador


def interpretar_intocaveis(texto: str, plantel: Sequence[Jogador]) -> frozenset[int]:
    """Um nome por linha; o que vem depois de "#" é comentário.

    Um nome que não está na equipa dá erro: se fosse ignorado, um engano a escrever
    deixava o jogador desprotegido sem ninguém dar por isso.
    """
    por_nome = {_simplificar(jogador.nome): jogador.id for jogador in plantel}
    nomes = [linha.split("#")[0].strip() for linha in texto.splitlines()]
    nomes = [nome for nome in nomes if nome]
    errados = [nome for nome in nomes if _simplificar(nome) not in por_nome]
    if errados:
        raise ErroConfiguracao(
            f"intocaveis.txt: não estão na tua equipa: {', '.join(errados)}. Corrige ou apaga."
        )
    return frozenset(por_nome[_simplificar(nome)] for nome in nomes)


def _simplificar(nome: str) -> str:
    """Sem acentos nem maiúsculas: "Dončić" e "doncic" são o mesmo."""
    separado = unicodedata.normalize("NFKD", nome.casefold())
    return " ".join("".join(c for c in separado if not unicodedata.combining(c)).split())
