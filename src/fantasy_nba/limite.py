"""Quem está perto do limite de jogos da semana. Sem rede."""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from fantasy_nba.calendario import DIAS_POR_SEMANA, Calendario
from fantasy_nba.campos import ler_inteiro, ler_lista, ler_objeto, tem_valor
from fantasy_nba.erros import ErroResposta
from fantasy_nba.liga import Equipa, ler_jogos_e_limite


@dataclass(frozen=True)
class ContagemDaEquipa:
    equipa: Equipa
    usados: int  # jogos contados até ontem
    hoje: int  # titulares com jogo hoje, sem os lesionados
    fora: int  # titulares com jogo hoje, mas dados como fora
    limite: int

    @property
    def previstos(self) -> int:
        """Depois do dia em que se atinge o limite, mais nenhum jogo conta."""
        return self.usados if self.ja_atingido else self.usados + self.hoje

    @property
    def ja_atingido(self) -> bool:
        return self.usados >= self.limite

    @property
    def a_mais(self) -> int:
        return max(0, self.previstos - self.limite)


def calcular_limite(calendario: Calendario, dias: Sequence[int], jogos_por_semana: int) -> int:
    """O limite desce com os dias sem jogos: 34 com 7 dias, 29 com 6, 24 com 5."""
    com_jogos = sum(dia in calendario.equipas_por_dia for dia in dias)
    return jogos_por_semana * com_jogos // DIAS_POR_SEMANA


def interpretar_jogos_usados(resposta: object, confronto: int) -> dict[int, int]:
    """Jogos contados até ontem, por equipa. Os de hoje estão só nos campos "Live"."""
    usados: dict[int, int] = {}
    for dados in ler_lista(resposta, "schedule"):
        if ler_inteiro(dados, "matchupPeriodId") != confronto:
            continue
        for nome in ("home", "away"):
            if tem_valor(dados, nome):
                lado = ler_objeto(dados, nome)
                jogos, _ = ler_jogos_e_limite(lado, ao_vivo=False)
                usados[ler_inteiro(lado, "teamId")] = jogos
    return usados


def contar_jogos(
    equipas: Mapping[int, Equipa],
    usados: Mapping[int, int],
    calendario: Calendario,
    dia: int,
    limite: int,
) -> list[ContagemDaEquipa]:
    """Uma contagem por equipa, da mais perto do limite para a mais longe."""
    contagens: list[ContagemDaEquipa] = []
    for numero, equipa in equipas.items():
        if numero not in usados:
            raise ErroResposta(f"a equipa {numero} não aparece no confronto")
        com_jogo = [
            membro.jogador
            for membro in equipa.plantel
            if membro.titular and calendario.joga(membro.jogador.equipa_nba, dia)
        ]
        fora = sum(jogador.estado == "OUT" for jogador in com_jogo)
        contagens.append(
            ContagemDaEquipa(equipa, usados[numero], len(com_jogo) - fora, fora, limite)
        )
    return sorted(contagens, key=lambda contagem: contagem.previstos, reverse=True)
