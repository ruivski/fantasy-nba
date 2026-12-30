"""Equipas, jogadores e confronto: interpretar as respostas da ESPN. Sem rede."""

from collections.abc import Mapping
from dataclasses import dataclass
from decimal import Decimal

from fantasy_nba.campos import (
    ler_booleano,
    ler_decimal,
    ler_inteiro,
    ler_lista,
    ler_objeto,
    ler_texto,
    tem_valor,
)
from fantasy_nba.erros import ErroResposta, SemAdversario
from fantasy_nba.regras import JOGOS_FEITOS, LUGARES, POSICAO_POSTE, TODOS_OS_LUGARES

POSICOES = ("PG", "SG", "SF", "PF", "C")
FORA_DO_CINCO = ("BE", "IR")


@dataclass(frozen=True)
class Jogador:
    id: int
    nome: str
    posicoes: tuple[str, ...]
    poste: bool  # conta para o máximo de postes no plantel
    lugares: frozenset[str]  # onde pode ser titular: posições, G, F e UTIL
    estado: str
    equipa_nba: int  # 0: sem equipa
    media: Decimal | None  # None: ainda não jogou esta época
    jogos_30_dias: int | None = None  # None: a ESPN não disse
    media_30_dias: Decimal | None = None  # None também se não jogou


@dataclass(frozen=True)
class JogadorDoPlantel:
    jogador: Jogador
    lugar: str
    largavel: bool  # a ESPN não deixa largar algumas estrelas
    bloqueado: bool  # já houve jogos hoje: as mudanças no plantel só contam amanhã
    jogo_comecou: bool  # o dele, hoje: já não pode mudar de lugar

    @property
    def titular(self) -> bool:
        return self.lugar not in FORA_DO_CINCO


@dataclass(frozen=True)
class JogadorLivre:
    jogador: Jogador
    em_espera: bool  # acabado de largar: só se contrata depois dos waivers
    bloqueado: bool


@dataclass(frozen=True)
class Equipa:
    id: int
    nome: str
    plantel: tuple[JogadorDoPlantel, ...]


@dataclass(frozen=True)
class Lado:
    """Uma das duas equipas de um confronto."""

    equipa: Equipa
    pontos: Decimal  # com os jogos de hoje
    pontos_ate_ontem: Decimal
    jogos: int
    limite_atingido: bool
    # Com o dia de hoje a meio. None: a ESPN não enviou, e só a página precisa disto.
    pontos_por_dia: Mapping[int, Decimal] | None = None


@dataclass(frozen=True)
class Confronto:
    numero: int
    meu: Lado
    adversario: Lado


def interpretar_dia(resposta: object) -> int:
    """Número do dia da época, como a ESPN o conta (1 é o primeiro dia com jogos)."""
    return ler_inteiro(resposta, "scoringPeriodId")


def encontrar_minha_equipa(resposta: object, swid: str) -> int:
    """O SWID do login é também o identificador do dono da equipa."""
    minhas = [
        ler_inteiro(equipa, "id")
        for equipa in ler_lista(resposta, "teams")
        if tem_valor(equipa, "owners") and swid in ler_lista(equipa, "owners")
    ]
    if len(minhas) != 1:
        raise ErroResposta(f"esperava encontrar 1 equipa tua, encontrei {len(minhas)}")
    return minhas[0]


def interpretar_nomes(resposta: object) -> dict[int, str]:
    return {
        ler_inteiro(equipa, "id"): ler_texto(equipa, "name")
        for equipa in ler_lista(resposta, "teams")
    }


def interpretar_equipas(resposta: object, epoca: int) -> dict[int, Equipa]:
    equipas: dict[int, Equipa] = {}
    for dados in ler_lista(resposta, "teams"):
        numero = ler_inteiro(dados, "id")
        plantel = tuple(
            _ler_jogador_do_plantel(entrada, epoca)
            for entrada in ler_lista(dados, "roster", "entries")
        )
        equipas[numero] = Equipa(id=numero, nome=ler_texto(dados, "name"), plantel=plantel)
    return equipas


def interpretar_livres(resposta: object, epoca: int) -> list[JogadorLivre]:
    livres: list[JogadorLivre] = []
    for dados in ler_lista(resposta, "players"):
        jogador = _ler_jogador(ler_objeto(dados, "player"), epoca)
        situacao = ler_texto(dados, "status")
        if situacao not in ("FREEAGENT", "WAIVERS"):
            raise ErroResposta(f"{jogador.nome} não está livre ({situacao})")
        livres.append(
            JogadorLivre(
                jogador=jogador,
                em_espera=situacao == "WAIVERS",
                bloqueado=ler_booleano(dados, "rosterLocked"),
            )
        )
    return livres


def interpretar_confronto_atual(resposta: object) -> int:
    return ler_inteiro(resposta, "status", "currentMatchupPeriod")


def interpretar_confronto(
    resposta: object, equipas: dict[int, Equipa], minha_equipa: int
) -> Confronto:
    """Encontra o meu confronto da semana atual."""
    numero = interpretar_confronto_atual(resposta)
    for dados in ler_lista(resposta, "schedule"):
        if ler_inteiro(dados, "matchupPeriodId") != numero:
            continue
        # Nos playoffs uma equipa pode ficar sem adversário.
        lados = [
            _ler_lado(ler_objeto(dados, nome), equipas)
            for nome in ("home", "away")
            if tem_valor(dados, nome)
        ]
        if minha_equipa not in [lado.equipa.id for lado in lados]:
            continue
        if len(lados) != 2:
            raise SemAdversario(f"não tens adversário no confronto {numero}")
        meu, adversario = sorted(lados, key=lambda lado: lado.equipa.id != minha_equipa)
        return Confronto(numero=numero, meu=meu, adversario=adversario)
    raise ErroResposta(f"a tua equipa não aparece no confronto {numero}")


def _ler_jogador_do_plantel(entrada: object, epoca: int) -> JogadorDoPlantel:
    numero = ler_inteiro(entrada, "lineupSlotId")
    lugar = LUGARES.get(numero)
    if lugar is None:
        raise ErroResposta(f"há um jogador num lugar que não conhecemos ({numero})")
    jogador = _ler_jogador(ler_objeto(entrada, "playerPoolEntry", "player"), epoca)
    return JogadorDoPlantel(
        jogador=jogador,
        lugar=lugar,
        largavel=ler_booleano(entrada, "playerPoolEntry", "player", "droppable"),
        bloqueado=ler_booleano(entrada, "playerPoolEntry", "rosterLocked"),
        jogo_comecou=ler_booleano(entrada, "playerPoolEntry", "lineupLocked"),
    )


def _ler_jogador(dados: object, epoca: int) -> Jogador:
    lugares = [LUGARES.get(n) for n in ler_lista(dados, "eligibleSlots") if isinstance(n, int)]
    posicoes = tuple(posicao for posicao in POSICOES if posicao in lugares)
    nome = ler_texto(dados, "fullName")
    if not posicoes:
        raise ErroResposta(f"{nome} não tem nenhuma posição")
    jogos_recentes, media_recente = _ler_30_dias(dados, epoca)
    return Jogador(
        id=ler_inteiro(dados, "id"),
        nome=nome,
        posicoes=posicoes,
        poste=ler_inteiro(dados, "defaultPositionId") == int(POSICAO_POSTE),
        lugares=frozenset(
            lugar for lugar in lugares if lugar is not None and lugar not in FORA_DO_CINCO
        ),
        estado=ler_texto(dados, "injuryStatus"),
        equipa_nba=ler_inteiro(dados, "proTeamId"),
        media=_ler_media(dados, nome, epoca),
        jogos_30_dias=jogos_recentes,
        media_30_dias=media_recente,
    )


def _ler_30_dias(dados: object, epoca: int) -> tuple[int | None, Decimal | None]:
    """Jogos e média dos últimos 30 dias, no bloco que a ESPN chama "03" + época."""
    for bloco in ler_lista(dados, "stats"):
        if not isinstance(bloco, dict) or bloco.get("id") != f"03{epoca}":
            continue
        # Sem jogos nesses dias, o bloco vem sem estatísticas.
        if not (tem_valor(bloco, "stats") and tem_valor(bloco["stats"], str(JOGOS_FEITOS))):
            return 0, None
        jogos = int(ler_decimal(bloco, "stats", str(JOGOS_FEITOS)))
        return jogos, ler_decimal(bloco, "appliedAverage") if jogos else None
    return None, None


def _ler_media(dados: object, nome: str, epoca: int) -> Decimal | None:
    total_da_epoca = f"00{epoca}"
    for bloco in ler_lista(dados, "stats"):
        if not isinstance(bloco, dict) or bloco.get("id") != total_da_epoca:
            continue
        if tem_valor(bloco, "appliedAverage"):
            return ler_decimal(bloco, "appliedAverage")
        jogou = tem_valor(bloco, "stats") and tem_valor(bloco["stats"], str(JOGOS_FEITOS))
        if jogou and ler_decimal(bloco, "stats", str(JOGOS_FEITOS)) > 0:
            raise ErroResposta(f"{nome} já jogou esta época, mas falta a média")
    return None


def ler_jogos_e_limite(lado: dict[str, object], ao_vivo: bool) -> tuple[int, bool]:
    """Jogos contados e se a ESPN já deu o limite como atingido. Ao vivo inclui os de hoje."""
    pontos = ler_decimal(lado, "totalPointsLive" if ao_vivo else "totalPoints")
    resumo = ler_objeto(lado, "cumulativeScoreLive" if ao_vivo else "cumulativeScore")
    if not tem_valor(resumo, "statBySlot"):
        # Normal antes do primeiro jogo, e só nessa altura.
        if pontos != 0:
            raise ErroResposta("há pontos no confronto, mas falta o número de jogos")
        return 0, False
    caminho = ("statBySlot", TODOS_OS_LUGARES)
    if ler_inteiro(resumo, *caminho, "statId") != JOGOS_FEITOS:
        raise ErroResposta("o limite do confronto não é em jogos feitos")
    return (
        int(ler_decimal(resumo, *caminho, "value")),
        ler_booleano(resumo, *caminho, "limitExceeded"),
    )


def _ler_lado(dados: dict[str, object], equipas: dict[int, Equipa]) -> Lado:
    numero = ler_inteiro(dados, "teamId")
    if numero not in equipas:
        raise ErroResposta(f"o confronto tem uma equipa desconhecida ({numero})")
    # Os campos "Live" incluem os jogos de hoje. A ESPN só os envia durante o confronto.
    ao_vivo = tem_valor(dados, "totalPointsLive") and tem_valor(dados, "cumulativeScoreLive")
    jogos, limite_atingido = ler_jogos_e_limite(dados, ao_vivo)
    pontos_por_dia = None
    if tem_valor(dados, "pointsByScoringPeriod"):
        por_dia = ler_objeto(dados, "pointsByScoringPeriod")
        pontos_por_dia = {int(dia): ler_decimal(por_dia, dia) for dia in por_dia}
    return Lado(
        equipa=equipas[numero],
        pontos=ler_decimal(dados, "totalPointsLive" if ao_vivo else "totalPoints"),
        pontos_ate_ontem=ler_decimal(dados, "totalPoints"),
        jogos=jogos,
        limite_atingido=limite_atingido,
        pontos_por_dia=pontos_por_dia,
    )
