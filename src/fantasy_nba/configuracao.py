"""Valida a configuração. Nunca mostra os valores dos segredos."""

from collections.abc import Mapping
from dataclasses import dataclass, field


class ErroConfiguracao(Exception):
    """A configuração está incompleta ou mal preenchida."""


@dataclass(frozen=True)
class Configuracao:
    id_liga: int
    epoca: int
    # repr=False: se este objeto for impresso ou aparecer num erro, os cookies não aparecem.
    espn_s2: str = field(repr=False)
    swid: str = field(repr=False)


def criar_configuracao(valores: Mapping[str, str | None]) -> Configuracao:
    """Converte os valores do .env e junta todos os problemas num só erro."""
    limpos = {nome: (valor or "").strip() for nome, valor in valores.items()}
    problemas: list[str] = []

    def texto(nome: str) -> str:
        valor = limpos.get(nome, "")
        if not valor:
            problemas.append(f"{nome} está em falta")
        return valor

    def inteiro(nome: str) -> int:
        valor = texto(nome)
        if not valor:
            return 0
        if not (valor.isascii() and valor.isdigit()):
            problemas.append(f"{nome} tem de ser um número inteiro")
            return 0
        return int(valor)

    id_liga = inteiro("ESPN_LEAGUE_ID")
    epoca = inteiro("ESPN_SEASON")
    espn_s2 = texto("ESPN_S2")
    swid = texto("SWID")
    if swid and not (swid.startswith("{") and swid.endswith("}")):
        problemas.append("SWID tem de incluir as chavetas: {...}")

    if problemas:
        raise ErroConfiguracao("; ".join(problemas))
    return Configuracao(id_liga=id_liga, epoca=epoca, espn_s2=espn_s2, swid=swid)
