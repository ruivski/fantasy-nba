"""O que dizer hoje, numa só mensagem. Sem nada a fazer, não há mensagem. Sem rede."""

from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass
from decimal import Decimal

from fantasy_nba.discord import TAMANHO_MAXIMO
from fantasy_nba.liga import Jogador, JogadorDoPlantel
from fantasy_nba.melhores import JogoEscolhido, JogoPossivel
from fantasy_nba.papel import Papeis
from fantasy_nba.trocas import Troca

# Palpites, a ajustar quando houver sugestões avaliadas. Abaixo disto não vale a pena incomodar.
GANHO_PARA_AVISAR = Decimal(5)
GANHO_NO_CINCO_PARA_AVISAR = Decimal(3)
# False: o olheiro só aparece nos dias em que também há algo a fazer.
OLHEIRO_TODOS_OS_DIAS = True


@dataclass(frozen=True)
class CincoDeHoje:
    """Só existe quando mudar o cinco compensa."""

    escolhidos: tuple[JogoEscolhido, ...]
    entram: frozenset[int]
    saem: tuple[Jogador, ...]  # titulares com jogo hoje que ficam melhor no banco
    ganho: Decimal


def comparar_cinco(
    plantel: Sequence[JogadorDoPlantel],
    jogos: Sequence[JogoPossivel],
    escolhidos: Sequence[JogoEscolhido],
    hoje: int,
) -> CincoDeHoje | None:
    """Compara os titulares de agora com os que o plano da semana usa hoje."""
    titulares = {membro.jogador.id: membro.jogador for membro in plantel if membro.titular}
    pontos = {jogo.jogador: jogo.pontos for jogo in jogos if jogo.dia == hoje}
    fixos = {jogo.jogador for jogo in jogos if jogo.dia == hoje and jogo.fixo}
    de_hoje = tuple(escolhido for escolhido in escolhidos if escolhido.jogo.dia == hoje)
    no_plano = {escolhido.jogo.jogador for escolhido in de_hoje}
    entram = frozenset(no_plano - titulares.keys())
    ganho = sum((pontos[jogador] for jogador in no_plano), Decimal(0)) - sum(
        (pontos.get(jogador, Decimal(0)) for jogador in titulares), Decimal(0)
    )
    # Sem ninguém para entrar, tirar um titular só poupava um jogo do limite.
    if not entram or ganho < GANHO_NO_CINCO_PARA_AVISAR:
        return None
    saem = tuple(
        jogador
        for numero, jogador in titulares.items()
        if numero in pontos and numero not in no_plano and numero not in fixos
    )
    return CincoDeHoje(de_hoje, entram, saem, ganho)


def escrever_aviso(
    melhor: Troca | None,
    excecoes: Mapping[int, str],
    papeis: Papeis,
    cinco: CincoDeHoje | None,
    mensagem_do_limite: str | None,
    primeiro_dia: bool,
    olheiro: Sequence[str] = (),
    duelo: str | None = None,
) -> str | None:
    """Primeiro o que há a fazer, depois o duelo. O olheiro vem no fim e é o único que se corta.

    O duelo não cria mensagens: só entra quando já há uma.
    """
    partes: list[str] = []
    if cinco:
        partes.append(_escrever_cinco(cinco))
    if melhor and melhor.ganho >= GANHO_PARA_AVISAR:
        partes.append(_escrever_troca(melhor, excecoes, papeis))
    if mensagem_do_limite:
        # Em bloco de código, o Discord mostra os asteriscos do WhatsApp e dá para copiar.
        partes.append(f"**Limite de jogos: cola isto no grupo**\n```\n{mensagem_do_limite}\n```")
    if not partes and primeiro_dia:
        # Uma vez por semana diz que está vivo: o silêncio não pode querer dizer "avariou".
        partes.append("Semana nova. Está tudo a funcionar e hoje não tens nada a fazer.")
    if not partes and olheiro and OLHEIRO_TODOS_OS_DIAS:
        partes.append("Hoje não tens nada a fazer.")
    if not partes:
        return None
    if duelo:
        partes.append(duelo)
    return _juntar_olheiro("\n\n".join(partes), olheiro)


def _juntar_olheiro(texto: str, linhas: Sequence[str]) -> str:
    """A primeira linha é o título. Junta as que couberem inteiras numa mensagem do Discord."""
    if not linhas:
        return texto
    separador = f"\n\n**{linhas[0]}**\n"
    for linha in linhas[1:]:
        # O Discord conta um emoji como dois caracteres.
        if _tamanho(texto + separador + linha) > TAMANHO_MAXIMO:
            break
        texto += separador + linha
        separador = "\n"
    return texto


def _tamanho(texto: str) -> int:
    return len(texto.encode("utf-16-le")) // 2


def _escrever_cinco(cinco: CincoDeHoje) -> str:
    linhas = [f"**Muda o cinco de hoje: +{cinco.ganho:.0f} pontos esperados**"]
    linhas += [
        f"{escolhido.lugar}: {escolhido.jogo.nome}" + _entra(escolhido, cinco.entram)
        for escolhido in cinco.escolhidos
    ]
    if cinco.saem:
        linhas.append(f"Para o banco: {', '.join(jogador.nome for jogador in cinco.saem)}")
    return "\n".join(linhas)


def _entra(escolhido: JogoEscolhido, entram: Collection[int]) -> str:
    return " ← está no banco" if escolhido.jogo.jogador in entram else ""


def _escrever_troca(troca: Troca, excecoes: Mapping[int, str], papeis: Papeis) -> str:
    sai = f"sai {troca.sai.nome}" if troca.sai else "tens uma vaga"
    linhas = [
        f"**Troca: entra {troca.entra.nome}, {sai}**",
        f"+{troca.ganho:.1f} pontos esperados até ao fim da semana",
    ]
    papel = papeis.papel(troca.entra.id)
    for colega in papel.colegas_fora if papel else ():
        volta = f", volta prevista {colega.regresso:%d/%m}" if colega.regresso else ""
        linhas.append(f"Atenção: tem jogado sem {colega.nome}{volta}")
    if troca.sai and troca.sai.id in excecoes:
        linhas.append(f"{troca.sai.nome} era intocável, mas {excecoes[troca.sai.id]}")
    return "\n".join(linhas)
