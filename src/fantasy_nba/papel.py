"""Quanto se espera que um jogador jogue, pelos minutos recentes e pelos colegas ausentes.

A ideia: a média da época diz o que ele faz por minuto. O que muda de semana para semana são
os minutos, e esses sobem quando faltam colegas importantes e descem quando eles voltam.
"""

from collections.abc import Mapping
from dataclasses import dataclass
from decimal import Decimal

from fantasy_nba.calendario import Calendario
from fantasy_nba.historico import Historico, JogoFeito

# Afinados nos dias 1 a 47 e medidos nos dias 48 a 69 (ver DECISOES.md).
PESO_DOS_RECENTES = Decimal("0.2")
MINUTOS_POR_MINUTO_EM_FALTA = Decimal("0.04")
JOGOS_RECENTES = 5
JOGOS_PARA_PREVER = 8
# Um colega conta como importante a partir daqui.
MINUTOS_DE_COLEGA = 20
JOGOS_DE_COLEGA = 3
MINUTOS_MINIMOS = Decimal(5)

# Palpite, por medir. Quem está em dúvida hoje, e quem está fora mas já passou a data prevista.
PROBABILIDADE_EM_DUVIDA = Decimal("0.5")


@dataclass(frozen=True)
class Papel:
    """O papel do jogador na equipa dele da NBA."""

    minutos_epoca: Decimal
    minutos_recentes: Decimal
    titular_recentes: int  # em quantos dos últimos JOGOS_RECENTES
    pontos_por_minuto: Decimal
    falta_normal: Decimal  # minutos de colegas ausentes nos jogos em que se baseia a previsão
    colegas_fora: tuple[Historico, ...]  # faltaram à maioria dos jogos recentes e estão fora


class Papeis:
    """Responde por jogador e dia. Só usa jogos anteriores a hoje."""

    def __init__(
        self, historicos: Mapping[int, Historico], calendario: Calendario, hoje: int
    ) -> None:
        self._historicos = historicos
        self._calendario = calendario
        self._hoje = hoje
        self._ausencias: dict[tuple[int, int], dict[int, Decimal]] = {}
        self._papeis: dict[int, Papel | None] = {}
        self._por_equipa: dict[int, list[Historico]] = {}
        for historico in historicos.values():
            self._por_equipa.setdefault(historico.equipa_nba, []).append(historico)

    def historico(self, jogador: int) -> Historico | None:
        return self._historicos.get(jogador)

    def probabilidade_de_jogar(self, jogador: int, estado: str, dia: int) -> Decimal:
        if estado == "ACTIVE":
            return Decimal(1)
        if estado != "OUT":
            return PROBABILIDADE_EM_DUVIDA if dia == self._hoje else Decimal(1)
        historico = self._historicos.get(jogador)
        if historico is None or historico.regresso is None or historico.fora_da_epoca:
            return Decimal(0)
        ja_pode = dia > self._hoje and self._calendario.data(dia) >= historico.regresso
        # As datas previstas costumam falhar: não contamos com ele a 100%.
        return PROBABILIDADE_EM_DUVIDA if ja_pode else Decimal(0)

    def pontos_se_jogar(self, jogador: int, dia: int) -> Decimal | None:
        """None quando fez poucos jogos para sabermos o papel dele."""
        papel = self.papel(jogador)
        if papel is None:
            return None
        equipa = self._historicos[jogador].equipa_nba
        em_falta = sum(
            (
                _media_de_minutos(colega.jogos, self._hoje)
                * (1 - self.probabilidade_de_jogar(colega.id, colega.estado, dia))
                for colega in self._importantes(equipa, self._hoje)
                if colega.id != jogador
            ),
            Decimal(0),
        )
        return papel.pontos_por_minuto * minutos_esperados(papel, em_falta)

    def papel(self, jogador: int) -> Papel | None:
        if jogador not in self._papeis:
            self._papeis[jogador] = self._analisar(jogador)
        return self._papeis[jogador]

    def _analisar(self, numero: int) -> Papel | None:
        historico = self._historicos.get(numero)
        if historico is None:
            return None
        jogos = [jogo for jogo in historico.jogos if jogo.dia < self._hoje]
        if len(jogos) < JOGOS_PARA_PREVER:
            return None
        recentes = jogos[-JOGOS_RECENTES:]
        faltas = [
            sum(
                (
                    minutos
                    for colega, minutos in self._ausentes(jogo.equipa_nba, jogo.dia).items()
                    if colega != numero
                ),
                Decimal(0),
            )
            for jogo in jogos
        ]
        minutos = sum((jogo.minutos for jogo in jogos), Decimal(0))
        return Papel(
            minutos_epoca=minutos / len(jogos),
            minutos_recentes=_media([jogo.minutos for jogo in recentes]),
            titular_recentes=sum(jogo.titular for jogo in recentes),
            pontos_por_minuto=sum((jogo.pontos for jogo in jogos), Decimal(0)) / minutos,
            falta_normal=(1 - PESO_DOS_RECENTES) * _media(faltas)
            + PESO_DOS_RECENTES * _media(faltas[-JOGOS_RECENTES:]),
            colegas_fora=self._colegas_fora(historico, recentes),
        )

    def _colegas_fora(
        self, historico: Historico, recentes: list[JogoFeito]
    ) -> tuple[Historico, ...]:
        fora = [
            colega
            for colega in self._importantes(historico.equipa_nba, self._hoje)
            if colega.id != historico.id
            and colega.estado == "OUT"
            and 2 * sum(colega.id in self._ausentes(j.equipa_nba, j.dia) for j in recentes)
            > len(recentes)
        ]
        fora.sort(key=lambda colega: _media_de_minutos(colega.jogos, self._hoje), reverse=True)
        return tuple(fora)

    def _importantes(self, equipa: int, antes_de: int) -> list[Historico]:
        return [
            colega
            for colega in self._por_equipa.get(equipa, [])
            if sum(jogo.dia < antes_de for jogo in colega.jogos) >= JOGOS_DE_COLEGA
            and _media_de_minutos(colega.jogos, antes_de) >= MINUTOS_DE_COLEGA
        ]

    def _ausentes(self, equipa: int, dia: int) -> dict[int, Decimal]:
        """Colegas importantes que não jogaram nesse dia, com a média de minutos até aí."""
        chave = (equipa, dia)
        if chave not in self._ausencias:
            self._ausencias[chave] = {
                colega.id: _media_de_minutos(colega.jogos, dia)
                for colega in self._importantes(equipa, dia)
                if all(jogo.dia != dia for jogo in colega.jogos)
            }
        return self._ausencias[chave]


def minutos_esperados(papel: Papel, em_falta: Decimal) -> Decimal:
    base = papel.minutos_epoca + PESO_DOS_RECENTES * (papel.minutos_recentes - papel.minutos_epoca)
    ajuste = MINUTOS_POR_MINUTO_EM_FALTA * (em_falta - papel.falta_normal)
    return max(MINUTOS_MINIMOS, base + ajuste)


def _media_de_minutos(jogos: tuple[JogoFeito, ...], antes_de: int) -> Decimal:
    return _media([jogo.minutos for jogo in jogos if jogo.dia < antes_de])


def _media(valores: list[Decimal]) -> Decimal:
    return sum(valores, Decimal(0)) / len(valores) if valores else Decimal(0)
