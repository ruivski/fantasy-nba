"""O que os meus jogadores fizeram na última noite, com graça mas sem inventar números. Sem rede.

Descreve, não prevê: nas nossas medições, uma má fase não chega para mandar trocar alguém
(ver DECISOES.md). Só fala numa troca quando as contas da semana já a encontraram.
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from decimal import Decimal
from enum import Enum

from fantasy_nba.historico import Historico, JogoFeito
from fantasy_nba.trocas import Troca

JOGOS_DA_FASE = 5
JOGOS_ANTES = 8  # com menos, não sabemos o que é normal nele
# Partes do que é normal no jogador. As três da má fase são as que foram medidas.
NOITE_DE_BAIXA = Decimal("0.7")
FASE_DE_BAIXA = Decimal("0.85")
MINUTOS_PERDIDOS = Decimal("0.85")
# Palpites: só decidem do que vale a pena falar.
NOITE_EM_ALTA = Decimal("1.4")
NOITE_PARA_ESQUECER = Decimal("0.5")
MAXIMO_POR_LADO = 2  # bons e maus, para a mensagem não crescer


class Noite(Enum):
    RECORDE = "recorde"
    EM_ALTA = "em alta"
    NORMAL = "normal"
    PARA_ESQUECER = "para esquecer"
    EM_BAIXA = "em baixa"


# Só opinião, nunca factos: os números vêm sempre dos dados.
FRASES: Mapping[Noite, tuple[str, ...]] = {
    Noite.RECORDE: (
        "Emoldura isto.",
        "Podes gabar-te no grupo.",
        "Ele não paga o jantar hoje.",
    ),
    Noite.EM_ALTA: (
        "Assim até parece fácil.",
        "Alguém comeu a sopa toda.",
        "Mais disto, por favor.",
    ),
    Noite.NORMAL: ("Noite calma, sem heróis nem vilões.", "Nada que mereça um filme."),
    Noite.PARA_ESQUECER: (
        "Fingimos que não vimos.",
        "O aro também não ajudou, de certeza.",
        "Acontece aos melhores.",
    ),
    Noite.EM_BAIXA: (
        "A paciência também tem limite de jogos.",
        "Já começa a ser um hábito.",
        "Fica debaixo de olho.",
    ),
}


@dataclass(frozen=True)
class Nota:
    jogador: int
    nome: str
    noite: Noite
    pontos: Decimal  # de ontem
    normal: Decimal  # média antes dos últimos JOGOS_DA_FASE
    fase: Decimal  # média dos últimos JOGOS_DA_FASE, com o de ontem
    minutos_normais: Decimal
    minutos_da_fase: Decimal

    @property
    def desvio(self) -> Decimal:
        return self.pontos - self.normal

    @property
    def perdeu_minutos(self) -> bool:
        return self.minutos_da_fase <= MINUTOS_PERDIDOS * self.minutos_normais


def observar(historicos: Sequence[Historico], ontem: int) -> list[Nota]:
    """Uma nota por jogador que jogou ontem, da melhor noite para a pior."""
    notas = [nota for historico in historicos if (nota := _avaliar(historico, ontem))]
    return sorted(notas, key=lambda nota: (-nota.desvio, nota.jogador))


def escrever_olheiro(
    notas: Sequence[Nota], trocas: Sequence[Troca], ganho_minimo: Decimal, ontem: int
) -> list[str]:
    """As linhas a mostrar. Vazio se ninguém jogou ontem.

    As trocas vêm da melhor para a pior e já respeitam os intocáveis.
    """
    bons = [nota for nota in notas if nota.noite in (Noite.RECORDE, Noite.EM_ALTA)]
    maus = [nota for nota in reversed(notas) if nota.noite in (Noite.EM_BAIXA, Noite.PARA_ESQUECER)]
    # Uma má fase interessa mais do que uma noite má. No resto, mantém-se a ordem.
    maus.sort(key=lambda nota: nota.noite is not Noite.EM_BAIXA)
    escolhidas = bons[:MAXIMO_POR_LADO] + maus[:MAXIMO_POR_LADO]
    if not escolhidas:
        escolhidas = list(notas[:1])
    return [_escrever(nota, trocas, ganho_minimo, ontem) for nota in escolhidas]


def _avaliar(historico: Historico, ontem: int) -> Nota | None:
    jogos = [jogo for jogo in historico.jogos if jogo.dia <= ontem]
    if not jogos or jogos[-1].dia != ontem:
        return None
    antes, fase = jogos[:-JOGOS_DA_FASE], jogos[-JOGOS_DA_FASE:]
    if len(antes) < JOGOS_ANTES:
        return None
    normal = _media_de_pontos(antes)
    if normal <= 0:
        return None
    pontos, media_da_fase = jogos[-1].pontos, _media_de_pontos(fase)
    if pontos > max(jogo.pontos for jogo in jogos[:-1]):
        noite = Noite.RECORDE
    elif pontos >= NOITE_EM_ALTA * normal:
        noite = Noite.EM_ALTA
    elif pontos <= NOITE_DE_BAIXA * normal and media_da_fase <= FASE_DE_BAIXA * normal:
        noite = Noite.EM_BAIXA
    elif pontos <= NOITE_PARA_ESQUECER * normal:
        noite = Noite.PARA_ESQUECER
    else:
        noite = Noite.NORMAL
    return Nota(
        jogador=historico.id,
        nome=historico.nome,
        noite=noite,
        pontos=pontos,
        normal=normal,
        fase=media_da_fase,
        minutos_normais=_media_de_minutos(antes),
        minutos_da_fase=_media_de_minutos(fase),
    )


def _escrever(nota: Nota, trocas: Sequence[Troca], ganho_minimo: Decimal, ontem: int) -> str:
    frases = FRASES[nota.noite]
    # Sempre a mesma no mesmo dia, para o ensaio e o envio serem iguais.
    frase = frases[(ontem + nota.jogador) % len(frases)]
    comparado = f"{nota.pontos:.0f} pontos, quando o normal é {nota.normal:.0f}"
    if nota.noite is Noite.RECORDE:
        return f"🏆 {nota.nome}: {nota.pontos:.0f} pontos, o melhor jogo da época dele. {frase}"
    if nota.noite is Noite.EM_ALTA:
        return f"🔥 {nota.nome}: {comparado}. {frase}"
    if nota.noite is Noite.PARA_ESQUECER:
        return f"🧊 {nota.nome}: {comparado}. {frase}"
    if nota.noite is Noite.NORMAL:
        return f"😴 O melhor foi {nota.nome}, com {nota.pontos:.0f} pontos. {frase}"
    perdidos = nota.minutos_normais - nota.minutos_da_fase
    causa = (
        f"Joga menos {perdidos:.0f} minutos por jogo."
        if nota.perdeu_minutos
        else "Não é por falta de minutos."
    )
    troca = next(
        (
            troca
            for troca in trocas
            if troca.sai and troca.sai.id == nota.jogador and troca.ganho >= ganho_minimo
        ),
        None,
    )
    fim = (
        f"Considera trocar por {troca.entra.nome}: +{troca.ganho:.0f} até ao fim da semana."
        if troca
        else frase
    )
    return (
        f"📉 {nota.nome}: {nota.pontos:.0f} pontos e média de {nota.fase:.0f} nos últimos "
        f"{JOGOS_DA_FASE} jogos (antes, {nota.normal:.0f}). {causa} {fim}"
    )


def _media_de_pontos(jogos: Sequence[JogoFeito]) -> Decimal:
    return sum((jogo.pontos for jogo in jogos), Decimal(0)) / len(jogos)


def _media_de_minutos(jogos: Sequence[JogoFeito]) -> Decimal:
    return sum((jogo.minutos for jogo in jogos), Decimal(0)) / len(jogos)
