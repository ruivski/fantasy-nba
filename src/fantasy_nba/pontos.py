"""Calcula os pontos de fantasy de um jogo. Funções puras: sem rede, datas ou ficheiros."""

from collections.abc import Mapping
from dataclasses import dataclass, fields
from decimal import Decimal


@dataclass(frozen=True)
class Estatisticas:
    """O que um jogador fez num jogo. Só contagens: o resto é calculado por nós."""

    pontos: int
    lancamentos_marcados: int
    lancamentos_tentados: int
    triplos_marcados: int
    triplos_tentados: int
    livres_marcados: int
    livres_tentados: int
    ressaltos_ofensivos: int
    ressaltos_defensivos: int
    assistencias: int
    roubos: int
    desarmes: int
    perdas_de_bola: int
    faltas_pessoais: int
    faltas_tecnicas: int
    faltas_flagrantes: int
    expulsoes: int
    desqualificacoes: int
    vitorias: int  # 1 se a equipa NBA ganhou

    def __post_init__(self) -> None:
        for campo in fields(self):
            if getattr(self, campo.name) < 0:
                raise ValueError(f"{campo.name} não pode ser negativo")
        for marcados, tentados in (
            (self.lancamentos_marcados, self.lancamentos_tentados),
            (self.triplos_marcados, self.triplos_tentados),
            (self.livres_marcados, self.livres_tentados),
        ):
            if marcados > tentados:
                raise ValueError("há mais lançamentos marcados do que tentados")


def contar(jogo: Estatisticas) -> dict[str, int]:
    """Quantas vezes acontece cada coisa que a liga pode pontuar."""
    ressaltos = jogo.ressaltos_ofensivos + jogo.ressaltos_defensivos
    com_dez_ou_mais = sum(
        valor >= 10
        for valor in (jogo.pontos, ressaltos, jogo.assistencias, jogo.roubos, jogo.desarmes)
    )
    return {
        "PTS": jogo.pontos,
        "3PM": jogo.triplos_marcados,
        # Um triplo falhado conta nos dois: também é um lançamento falhado.
        "FGMI": jogo.lancamentos_tentados - jogo.lancamentos_marcados,
        "3PMI": jogo.triplos_tentados - jogo.triplos_marcados,
        "FTMI": jogo.livres_tentados - jogo.livres_marcados,
        "OREB": jogo.ressaltos_ofensivos,
        "DREB": jogo.ressaltos_defensivos,
        "AST": jogo.assistencias,
        "STL": jogo.roubos,
        "BLK": jogo.desarmes,
        "TO": jogo.perdas_de_bola,
        "PF": jogo.faltas_pessoais,
        "TF": jogo.faltas_tecnicas,
        "FF": jogo.faltas_flagrantes,
        "EJ": jogo.expulsoes,
        "DQ": jogo.desqualificacoes,
        # Acumulam: um triplo-duplo também é um duplo-duplo.
        "DD": int(com_dez_ou_mais >= 2),
        "TD": int(com_dez_ou_mais >= 3),
        "QD": int(com_dez_ou_mais >= 4),
        "TW": jogo.vitorias,
    }


def calcular_pontos(jogo: Estatisticas, pontos_por: Mapping[str, Decimal]) -> Decimal:
    """Soma, para cada regra da liga, a contagem vezes o valor."""
    contagens = contar(jogo)
    desconhecidas = pontos_por.keys() - contagens.keys()
    if desconhecidas:
        raise ValueError(f"não sabemos contar: {', '.join(sorted(desconhecidas))}")
    return sum((contagens[nome] * valor for nome, valor in pontos_por.items()), Decimal(0))
