"""Calendário da NBA e semanas da liga. Sem rede nem datas escondidas."""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, timedelta

from fantasy_nba.campos import ler_inteiro, ler_lista, ler_objeto
from fantasy_nba.erros import ErroResposta

DIAS_POR_SEMANA = 7
DIAS_DA_SEMANA = ("Segunda", "Terça", "Quarta", "Quinta", "Sexta", "Sábado", "Domingo")
# Os jogos começam entre as 17h e as 5h UTC. Recuar 10 horas dá a data nos Estados Unidos.
RECUO_PARA_DATA_LOCAL = timedelta(hours=10)


@dataclass(frozen=True)
class Calendario:
    primeira_data: date  # a data do dia 1 da época
    ultimo_dia: int
    equipas_por_dia: Mapping[int, frozenset[int]]  # só dias com jogos
    adversarios: Mapping[tuple[int, int], int] = field(default_factory=dict)  # (equipa, dia)

    def data(self, dia: int) -> date:
        return self.primeira_data + timedelta(days=dia - 1)

    def joga(self, equipa_nba: int, dia: int) -> bool:
        return equipa_nba in self.equipas_por_dia.get(dia, frozenset())


def interpretar_calendario(resposta: object) -> Calendario:
    por_dia: dict[int, set[int]] = {}
    datas_do_dia_1: set[date] = set()
    adversarios: dict[tuple[int, int], int] = {}
    for equipa in ler_lista(resposta, "settings", "proTeams"):
        numero = ler_inteiro(equipa, "id")
        jogos_por_dia = ler_objeto(equipa, "proGamesByScoringPeriod")
        for chave in jogos_por_dia:
            for jogo in ler_lista(jogos_por_dia, chave):
                dia = ler_inteiro(jogo, "scoringPeriodId")
                inicio = datetime.fromtimestamp(ler_inteiro(jogo, "date") / 1000, tz=UTC)
                data = (inicio - RECUO_PARA_DATA_LOCAL).date()
                datas_do_dia_1.add(data - timedelta(days=dia - 1))
                por_dia.setdefault(dia, set()).add(numero)
                adversarios[numero, dia] = _ler_adversario(jogo, numero)
    if not por_dia:
        raise ErroResposta("o calendário da NBA veio vazio")
    if len(datas_do_dia_1) != 1:
        raise ErroResposta("os dias do calendário não batem certo com as datas dos jogos")
    return Calendario(
        primeira_data=datas_do_dia_1.pop(),
        ultimo_dia=max(por_dia),
        equipas_por_dia={dia: frozenset(equipas) for dia, equipas in por_dia.items()},
        adversarios=adversarios,
    )


def _ler_adversario(jogo: object, equipa: int) -> int:
    as_duas = [ler_inteiro(jogo, "homeProTeamId"), ler_inteiro(jogo, "awayProTeamId")]
    if equipa not in as_duas:
        raise ErroResposta(f"o calendário da equipa {equipa} tem um jogo de outras equipas")
    as_duas.remove(equipa)
    return as_duas[0]


def interpretar_semanas_por_confronto(resposta: object) -> dict[int, list[int]]:
    """Que semanas da época tem cada confronto. Nos playoffs são duas."""
    confrontos = ler_objeto(resposta, "settings", "scheduleSettings", "matchupPeriods")
    semanas: dict[int, list[int]] = {}
    for numero in confrontos:
        lista = ler_lista(confrontos, numero)
        if not lista or not all(isinstance(semana, int) for semana in lista):
            raise ErroResposta(f"o confronto {numero} não tem semanas válidas")
        semanas[int(numero)] = [semana for semana in lista if isinstance(semana, int)]
    return semanas


def dividir_em_semanas(calendario: Calendario) -> list[range]:
    """Semanas de segunda a domingo. As que a pausa do All-Star atravessa contam como uma só."""
    fim_da_primeira = DIAS_POR_SEMANA - calendario.primeira_data.weekday()
    limites = [0, *range(fim_da_primeira, calendario.ultimo_dia, DIAS_POR_SEMANA)]
    limites.append(calendario.ultimo_dia)
    pausa = _maior_pausa(calendario)
    # Apaga as fronteiras entre semanas que caem no meio da pausa.
    limites = [fim for fim in limites if not (fim in pausa and fim + 1 in pausa)]
    return [range(inicio + 1, fim + 1) for inicio, fim in zip(limites, limites[1:], strict=False)]


def dias_do_confronto(
    calendario: Calendario, semanas_por_confronto: Mapping[int, Sequence[int]], numero: int
) -> list[int]:
    semanas = dividir_em_semanas(calendario)
    esperadas = max(semana for lista in semanas_por_confronto.values() for semana in lista)
    if len(semanas) != esperadas:
        raise ErroResposta(f"a liga tem {esperadas} semanas e o calendário dá {len(semanas)}")
    if numero not in semanas_por_confronto:
        raise ErroResposta(f"o confronto {numero} não está no calendário da liga")
    return [dia for semana in semanas_por_confronto[numero] for dia in semanas[semana - 1]]


def _maior_pausa(calendario: Calendario) -> range:
    com_jogos = sorted(calendario.equipas_por_dia)
    pausas = [
        range(antes + 1, depois) for antes, depois in zip(com_jogos, com_jogos[1:], strict=False)
    ]
    return max(pausas, key=len, default=range(0))
