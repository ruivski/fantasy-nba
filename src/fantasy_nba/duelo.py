"""Quem deve ganhar a semana, e o que vale essa previsão. Sem rede.

Pontos feitos até ontem, mais os esperados nos melhores jogos que faltam a cada equipa.
Assume que o adversário põe sempre o melhor cinco e que ninguém faz mais contratações.

Não dá uma percentagem: foi medida e não era melhor do que uma conta simples (ver DECISOES.md).
"""

from collections import Counter
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from fantasy_nba.calendario import DIAS_DA_SEMANA, Calendario
from fantasy_nba.liga import JogadorDoPlantel
from fantasy_nba.melhores import JogoEscolhido

# Quanto a diferença prevista falhou em média, conforme os dias que faltam (com o de hoje).
# Medido nos 27 confrontos fechados até ao dia 62. Semanas mais longas nunca foram medidas.
ERRO_TIPICO = {1: 35, 2: 50, 3: 60, 4: 65, 5: 95, 6: 95, 7: 105}
JOGOS_DE_VANTAGEM = 2  # num dia, para valer a pena falar dele


@dataclass(frozen=True)
class LadoDoDuelo:
    feitos: Decimal  # até ontem: os jogos de hoje contam como esperados
    esperados: Decimal
    jogos_por_dia: Counter[int]  # os que faltam e devem contar

    @property
    def total(self) -> Decimal:
        return self.feitos + self.esperados

    @property
    def jogos(self) -> int:
        return self.jogos_por_dia.total()


@dataclass(frozen=True)
class Duelo:
    meu: LadoDoDuelo
    adversario: LadoDoDuelo
    dias: tuple[int, ...]  # os que faltam, com o de hoje
    fora: tuple[str, ...]  # titulares dele lesionados que tinham jogo até ao fim da semana
    ja_ha_pontos_hoje: bool = False

    @property
    def diferenca(self) -> Decimal:
        return self.meu.total - self.adversario.total

    @property
    def erro_tipico(self) -> int | None:
        return ERRO_TIPICO.get(len(self.dias))

    @property
    def em_aberto(self) -> bool:
        return self.erro_tipico is None or abs(self.diferenca) <= self.erro_tipico

    @property
    def melhor_dia(self) -> int | None:
        """O dia, depois de hoje, em que tenho mais jogos a mais do que ele."""
        vantagem = {
            dia: self.meu.jogos_por_dia[dia] - self.adversario.jogos_por_dia[dia]
            for dia in self.dias[1:]
        }
        # No empate, o mais próximo.
        melhor = max(vantagem, key=lambda dia: (vantagem[dia], -dia), default=None)
        return melhor if melhor and vantagem[melhor] >= JOGOS_DE_VANTAGEM else None


def prever_lado(feitos: Decimal, escolhidos: Sequence[JogoEscolhido]) -> LadoDoDuelo:
    return LadoDoDuelo(
        feitos=feitos,
        esperados=sum((escolhido.jogo.pontos for escolhido in escolhidos), Decimal(0)),
        jogos_por_dia=Counter(escolhido.jogo.dia for escolhido in escolhidos),
    )


def titulares_fora(
    plantel: Sequence[JogadorDoPlantel], calendario: Calendario, dias: Sequence[int]
) -> tuple[str, ...]:
    return tuple(
        membro.jogador.nome
        for membro in plantel
        if membro.titular
        and membro.jogador.estado == "OUT"
        and any(calendario.joga(membro.jogador.equipa_nba, dia) for dia in dias)
    )


def escrever_duelo(duelo: Duelo, data_do_dia: Callable[[int], date]) -> str:
    meu, dele = round(duelo.meu.total), round(duelo.adversario.total)
    diferenca = meu - dele  # dos arredondados, para bater certo com a linha de baixo
    if diferenca == 0:
        titulo = "empate à vista"
    else:
        titulo = f"{abs(diferenca)} pontos {'à frente' if diferenca > 0 else 'atrás'}"
    linhas = [
        f"**Duelo da semana: {titulo}, se correr como previsto**",
        f"Tu {meu}, adversário {dele}. "
        f"Jogos que faltam: {duelo.meu.jogos} teus, {duelo.adversario.jogos} dele.",
    ]
    if duelo.erro_tipico is None:
        linhas.append("Ainda está em aberto: falta mais de uma semana.")
    elif duelo.em_aberto:
        linhas.append(
            f"Ainda está em aberto: nesta altura da semana o erro médio é de {duelo.erro_tipico}."
        )
    else:
        linhas.append(
            f"É mais do que o erro médio nesta altura da semana, que é de {duelo.erro_tipico}."
        )
    if duelo.ja_ha_pontos_hoje:
        linhas.append("Os jogos de hoje já começaram, mas aqui ainda contam como previsão.")
    if duelo.fora:
        linhas.append(f"Titulares dele fora: {', '.join(duelo.fora)}")
    if (dia := duelo.melhor_dia) is not None:
        nome = DIAS_DA_SEMANA[data_do_dia(dia).weekday()].lower()
        linhas.append(
            f"O teu melhor dia é {nome}: {duelo.meu.jogos_por_dia[dia]} jogos teus, "
            f"{duelo.adversario.jogos_por_dia[dia]} dele."
        )
    return "\n".join(linhas)
