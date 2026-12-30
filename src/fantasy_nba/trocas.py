"""Que jogador livre contratar hoje, e quem largar. Sem rede.

O ganho de uma troca é a diferença entre o melhor plano da semana com e sem ela. Assim só
contam os jogos em que o jogador novo entrava mesmo no cinco e cabia no limite.
"""

from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass
from decimal import Decimal

from fantasy_nba.calendario import Calendario
from fantasy_nba.liga import Jogador, JogadorDoPlantel, JogadorLivre
from fantasy_nba.melhores import JogoPossivel, escolher_melhores
from fantasy_nba.papel import Papeis
from fantasy_nba.previsao import prever_jogos, prever_plantel


@dataclass(frozen=True)
class Troca:
    entra: Jogador
    sai: Jogador | None  # None: há uma vaga no plantel
    desde: int  # primeiro dia em que conta
    ganho: Decimal  # pontos esperados a mais até ao fim da semana
    dias_no_cinco: tuple[int, ...]  # do jogador que entra


@dataclass(frozen=True)
class Situacao:
    plantel: Sequence[JogadorDoPlantel]
    calendario: Calendario
    dias: Sequence[int]  # todos os do confronto
    hoje: int
    por_usar: int  # jogos que faltam até ao limite
    lugares: Mapping[str, int]
    maximo_postes: int
    papeis: Papeis


def procurar_trocas(
    situacao: Situacao, livres: Sequence[JogadorLivre], intocaveis: Collection[int]
) -> list[Troca]:
    """As trocas que dão pontos, da melhor para a pior."""
    ativos = [membro for membro in situacao.plantel if membro.lugar != "IR"]
    jogos = prever_plantel(
        ativos, situacao.calendario, situacao.dias, situacao.hoje, situacao.papeis
    )
    sem_troca = _pontos(situacao, jogos)[0]
    saidas: list[JogadorDoPlantel | None] = [
        membro for membro in ativos if membro.largavel and membro.jogador.id not in intocaveis
    ]
    vagas = sum(quantos for lugar, quantos in situacao.lugares.items() if lugar != "IR")
    if len(ativos) < vagas:
        saidas.append(None)

    trocas: list[Troca] = []
    for livre in livres:
        # Em espera (waivers) não se contrata na hora.
        if livre.em_espera:
            continue
        jogos_de_quem_entra = _prever(situacao, [livre.jogador])
        for saida in saidas:
            if not _respeita_os_postes(situacao, livre.jogador, saida):
                continue
            # Depois do primeiro jogo do dia, a ESPN só aplica a troca amanhã.
            bloqueada = livre.bloqueado or (saida is not None and saida.bloqueado)
            desde = situacao.hoje + 1 if bloqueada else situacao.hoje
            depois = [
                jogo
                for jogo in jogos
                if saida is None or jogo.jogador != saida.jogador.id or jogo.dia < desde
            ] + [jogo for jogo in jogos_de_quem_entra if jogo.dia >= desde]
            total, no_cinco = _pontos(situacao, depois)
            if total > sem_troca:
                trocas.append(
                    Troca(
                        entra=livre.jogador,
                        sai=saida.jogador if saida else None,
                        desde=desde,
                        ganho=total - sem_troca,
                        dias_no_cinco=tuple(no_cinco.get(livre.jogador.id, ())),
                    )
                )
    # No empate, fica quem tem melhor média a entrar e pior a sair.
    return sorted(trocas, key=lambda t: (-t.ganho, -_media(t.entra), _media(t.sai), t.entra.id))


def _respeita_os_postes(situacao: Situacao, entra: Jogador, saida: JogadorDoPlantel | None) -> bool:
    if not entra.poste:
        return True
    # Conta também o IR: não sabemos se a ESPN o deixa de fora, e assim nunca falhamos por excesso.
    postes = sum(membro.jogador.poste for membro in situacao.plantel)
    sai_um = saida is not None and saida.jogador.poste
    return postes + 1 - sai_um <= situacao.maximo_postes


def _prever(situacao: Situacao, jogadores: Sequence[Jogador]) -> list[JogoPossivel]:
    return prever_jogos(
        jogadores, situacao.calendario, situacao.dias, situacao.hoje, situacao.papeis
    )


def _pontos(
    situacao: Situacao, jogos: Sequence[JogoPossivel]
) -> tuple[Decimal, dict[int, list[int]]]:
    """Total do melhor plano e os dias em que cada jogador entra no cinco."""
    escolhidos = escolher_melhores(jogos, situacao.lugares, situacao.por_usar)
    dias: dict[int, list[int]] = {}
    for escolhido in escolhidos:
        dias.setdefault(escolhido.jogo.jogador, []).append(escolhido.jogo.dia)
    return sum((e.jogo.pontos for e in escolhidos), Decimal(0)), dias


def _media(jogador: Jogador | None) -> Decimal:
    return (jogador.media if jogador else None) or Decimal(0)
