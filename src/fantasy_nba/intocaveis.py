"""Lista de jogadores que nunca se largam. Lê o texto; quem abre o ficheiro é o cli."""

import unicodedata
from collections.abc import Collection, Mapping, Sequence
from datetime import date, timedelta
from decimal import Decimal

from fantasy_nba.configuracao import ErroConfiguracao
from fantasy_nba.historico import Historico
from fantasy_nba.liga import Jogador, JogadorDoPlantel

# Quanto tem de cair a média dos últimos 30 dias para um intocável o deixar de ser.
# Com 0,80 nunca aconteceu na liga até ao dia 69; com 0,85 aconteceu a 5 jogadores.
QUEDA_GRAVE = Decimal("0.85")
LESAO_LONGA = timedelta(days=30)
JOGOS_PARA_CONTAR = 8  # com menos jogos, uma má fase pode ser só azar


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


def procurar_excecoes(
    plantel: Sequence[JogadorDoPlantel],
    intocaveis: Collection[int],
    lugares: Mapping[str, int],
    historicos: Mapping[int, Historico],
    hoje: date,
) -> dict[int, str]:
    """Intocáveis que hoje se podem largar, com o motivo."""
    no_ir = sum(membro.lugar == "IR" for membro in plantel)
    ir_cheio = no_ir >= lugares.get("IR", 0)
    excecoes: dict[int, str] = {}
    for membro in plantel:
        jogador = membro.jogador
        if jogador.id not in intocaveis or membro.lugar == "IR":
            continue
        historico = historicos.get(jogador.id)
        if ir_cheio and historico and _lesao_longa(historico, hoje):
            volta = "só volta na próxima época"
            if historico.regresso and not historico.fora_da_epoca:
                volta = f"só deve voltar a {historico.regresso:%d/%m}"
            excecoes[jogador.id] = f"{volta} e o IR está cheio"
        elif _em_ma_forma(jogador):
            excecoes[jogador.id] = (
                f"média de {jogador.media_30_dias:.1f} nos últimos 30 dias, "
                f"contra {jogador.media:.1f} na época"
            )
    return excecoes


def _lesao_longa(historico: Historico, hoje: date) -> bool:
    if historico.estado != "OUT":
        return False
    if historico.fora_da_epoca:
        return True
    return historico.regresso is not None and historico.regresso - hoje >= LESAO_LONGA


def _em_ma_forma(jogador: Jogador) -> bool:
    if jogador.media is None or jogador.media_30_dias is None:
        return False
    jogos = jogador.jogos_30_dias or 0
    return jogos >= JOGOS_PARA_CONTAR and jogador.media_30_dias < QUEDA_GRAVE * jogador.media


def _simplificar(nome: str) -> str:
    """Sem acentos nem maiúsculas: "Dončić" e "doncic" são o mesmo."""
    separado = unicodedata.normalize("NFKD", nome.casefold())
    return " ".join("".join(c for c in separado if not unicodedata.combining(c)).split())
