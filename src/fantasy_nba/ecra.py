"""Transforma os dados em texto para o terminal. Sem rede nem datas escondidas."""

from collections.abc import Callable, Mapping, Sequence
from datetime import date, datetime
from decimal import Decimal

from fantasy_nba.liga import Confronto, Equipa, Jogador, JogadorDoPlantel, JogadorLivre
from fantasy_nba.limite import ContagemDaEquipa
from fantasy_nba.melhores import JogoEscolhido, JogoPossivel
from fantasy_nba.papel import JOGOS_RECENTES, Papeis
from fantasy_nba.prova import Relatorio
from fantasy_nba.regras import LUGARES, Regras
from fantasy_nba.trocas import Troca

EFEITO_A_MOSTRAR = Decimal("0.02")  # abaixo de 2% o adversário é normal
DIAS_DA_SEMANA = ("Segunda", "Terça", "Quarta", "Quinta", "Sexta", "Sábado", "Domingo")
ESTADOS = {
    "ACTIVE": "",
    "OUT": "fora",
    "DAY_TO_DAY": "em dúvida",
    "QUESTIONABLE": "em dúvida",
    "DOUBTFUL": "pouco provável",
    "SUSPENSION": "suspenso",
}


def descrever_regras(regras: Regras) -> str:
    pontos = sorted(regras.pontos.items(), key=lambda par: par[1], reverse=True)
    linhas = [
        f"Formato: {regras.formato}, {regras.equipas} equipas",
        "Lugares: " + ", ".join(f"{total} {nome}" for nome, total in regras.lugares.items()),
        f"Limites em 7 dias com jogos: {regras.jogos_por_semana} jogos, "
        f"{regras.contratacoes_por_semana} contratações",
        f"Máximo de postes: {regras.maximo_postes}",
        "Pontos:",
        *(f"  {nome:<5}{valor:>6}" for nome, valor in pontos),
    ]
    return "\n".join(linhas)


def descrever_confronto(confronto: Confronto) -> str:
    linhas = [f"CONFRONTO {confronto.numero}"]
    for lado in (confronto.meu, confronto.adversario):
        aviso = " (limite atingido)" if lado.limite_atingido else ""
        linhas.append(
            f"  {lado.equipa.nome:<24}{lado.pontos:>8.2f} pontos  {lado.jogos:>2} jogos{aviso}"
        )
    return "\n".join(linhas)


def descrever_equipa(equipa: Equipa) -> str:
    ordem = list(LUGARES.values())
    plantel = sorted(equipa.plantel, key=lambda membro: ordem.index(membro.lugar))
    linhas = [f"A MINHA EQUIPA: {equipa.nome}"]
    linhas += [
        _linha(membro.lugar, membro.jogador, "a titular!" if _fora_a_titular(membro) else "")
        for membro in plantel
    ]
    return "\n".join(linhas)


def descrever_livres(livres: Sequence[JogadorLivre], quantos: int) -> str:
    ordenados = sorted(livres, key=lambda livre: livre.jogador.media or Decimal(0), reverse=True)
    linhas = [f"LIVRES: os {quantos} com melhor média, entre os {len(livres)} mais usados na ESPN"]
    linhas += [
        _linha("", livre.jogador, "em espera" if livre.em_espera else "")
        for livre in ordenados[:quantos]
    ]
    return "\n".join(linhas)


def descrever_prova(relatorio: Relatorio, confrontos: int, nomes: Mapping[int, str]) -> str:
    linhas = [f"PROVA: {confrontos} confrontos fechados", "Comparações com a ESPN:"]
    linhas += [f"  {tipo:<20}{total:>6}" for tipo, total in relatorio.comparados.items()]
    if relatorio.ajustes:
        linhas.append("Correções manuais do gestor da liga:")
        linhas += [
            f"  confronto {numero}, {nomes[equipa]}: {ajuste}"
            for numero, equipa, ajuste in relatorio.ajustes
        ]
    if relatorio.diferencas:
        linhas.append(f"FALHOU: {len(relatorio.diferencas)} diferenças")
        linhas += [f"- {diferenca}" for diferenca in relatorio.diferencas]
    elif relatorio.passou:
        linhas.append("PASSOU: nenhuma diferença.")
    else:
        linhas.append("SEM PROVA: não havia nada para comparar.")
    return "\n".join(linhas)


def descrever_limite(contagens: Sequence[ContagemDaEquipa], confronto: int, limite: int) -> str:
    linhas = [
        f"LIMITE DE JOGOS: confronto {confronto}, máximo de {limite}",
        f"  {'':<24}{'até ontem':>10}{'hoje':>6}{'total':>7}",
    ]
    for contagem in contagens:
        texto = (
            f"  {contagem.equipa.nome:<24}{contagem.usados:>10}{contagem.hoje:>6}"
            f"{contagem.previstos:>7}  {_situacao(contagem)}"
        )
        linhas.append(texto.rstrip())
    linhas.append("Hoje: titulares com jogo, sem os dados como fora. O cinco ainda pode mudar.")
    return "\n".join(linhas)


def escrever_mensagem_do_limite(
    contagens: Sequence[ContagemDaEquipa], confronto: int, limite: int, momento: datetime
) -> str | None:
    """Texto para colar no WhatsApp. None se hoje ninguém for passar o limite."""
    em_risco = [c for c in contagens if c.a_mais and not c.ja_atingido]
    if not em_risco:
        return None
    # No WhatsApp, os asteriscos põem o texto a negrito.
    linhas = [f"⚠️ *Limite de jogos*: confronto {confronto}, máximo de {limite}"]
    linhas += [
        f"- {c.equipa.nome}: {c.usados} usados + {c.hoje} titulares hoje = {c.previstos}. "
        f"*Passa por {c.a_mais}*"
        for c in em_risco
    ]
    linhas.append(
        f"Visto às {momento:%H:%M}, a contar com quem está em dúvida. O cinco ainda pode mudar."
    )
    return "\n".join(linhas)


def descrever_plano(
    escolhidos: Sequence[JogoEscolhido],
    de_fora: Sequence[JogoPossivel],
    data_do_dia: Callable[[int], date],
    por_usar: int,
) -> str:
    total = sum((escolhido.jogo.pontos for escolhido in escolhidos), Decimal(0))
    linhas = [
        f"MELHORES JOGOS ATÉ AO FIM DA SEMANA: {len(escolhidos)} de {por_usar} por usar, "
        f"{total:.0f} pontos esperados"
    ]
    for dia in sorted({e.jogo.dia for e in escolhidos} | {jogo.dia for jogo in de_fora}):
        data = data_do_dia(dia)
        linhas.append(f"{DIAS_DA_SEMANA[data.weekday()]} {data:%d/%m}")
        linhas += [
            f"  {e.lugar:<5}{e.jogo.nome:<26}{e.jogo.pontos:5.1f}"
            for e in escolhidos
            if e.jogo.dia == dia
        ]
        fora = [f"{jogo.nome} ({jogo.pontos:.1f})" for jogo in de_fora if jogo.dia == dia]
        if fora:
            linhas.append(f"  fica de fora: {', '.join(fora)}")
    linhas.append("Datas dos Estados Unidos: os jogos da noite são de madrugada em Portugal.")
    return "\n".join(linhas)


def descrever_trocas(
    trocas: Sequence[Troca],
    data_do_dia: Callable[[int], date],
    outras: int,
    excecoes: Mapping[int, str],
    papeis: Papeis,
) -> str:
    if not trocas:
        return "TROCA DO DIA: nenhuma dá mais pontos esta semana. Fica como estás."
    melhor = trocas[0]
    entra, sai = melhor.entra, melhor.sai
    linhas = [
        f"TROCA DO DIA: +{melhor.ganho:.1f} pontos esperados até ao fim da semana",
        f"  entra  {_com_media(entra)}",
        *_descrever_papel(entra, papeis),
        f"  sai    {_com_media(sai) if sai else 'ninguém, tens uma vaga'}",
        *(_descrever_papel(sai, papeis) if sai else []),
        "  no cinco: "
        + ", ".join(
            _descrever_dia(entra, dia, data_do_dia(dia), papeis) for dia in melhor.dias_no_cinco
        ),
        f"  conta a partir de {data_do_dia(melhor.desde):%d/%m}",
    ]
    if sai:
        linhas += [f"  atenção: {aviso}" for aviso in _avisos(entra, sai, excecoes)]
    if trocas[1 : outras + 1]:
        linhas.append("Outras:")
        linhas += [
            f"  +{troca.ganho:.1f}  {_com_media(troca.entra)}"
            + (f" por {troca.sai.nome}" if troca.sai else "")
            for troca in trocas[1 : outras + 1]
        ]
    return "\n".join(linhas)


def _descrever_dia(jogador: Jogador, dia: int, data: date, papeis: Papeis) -> str:
    texto = f"{DIAS_DA_SEMANA[data.weekday()].lower()} {data:%d/%m}"
    efeito = papeis.efeito_do_adversario(jogador.equipa_nba, dia)
    if abs(efeito - 1) < EFEITO_A_MOSTRAR:
        return texto
    return f"{texto} (adversário {'fácil' if efeito > 1 else 'difícil'})"


def _descrever_papel(jogador: Jogador, papeis: Papeis) -> list[str]:
    linhas = []
    papel = papeis.papel(jogador.id)
    if papel is None:
        linhas.append("fez poucos jogos: a previsão é só a média da época")
    else:
        linhas.append(
            f"minutos: {papel.minutos_epoca:.0f} na época, {papel.minutos_recentes:.0f} nos "
            f"últimos {JOGOS_RECENTES}; titular em {papel.titular_recentes} de {JOGOS_RECENTES}"
        )
        for colega in papel.colegas_fora:
            volta = f"volta prevista {colega.regresso:%d/%m}" if colega.regresso else "sem data"
            linhas.append(f"tem jogado sem {colega.nome} ({volta})")
    historico = papeis.historico(jogador.id)
    if historico and historico.regresso and jogador.estado != "ACTIVE":
        linhas.append(f"lesionado, volta prevista {historico.regresso:%d/%m}")
    return [f"           {linha}" for linha in linhas]


def _avisos(entra: Jogador, sai: Jogador, excecoes: Mapping[int, str]) -> list[str]:
    avisos = []
    if sai.id in excecoes:
        avisos.append(f"{sai.nome} era intocável, mas {excecoes[sai.id]}.")
    if (entra.media or 0) < (sai.media or 0):
        avisos.append("quem sai tem melhor média na época. Só compensa esta semana.")
    if (entra.media_30_dias or 0) < (sai.media_30_dias or 0):
        avisos.append("quem sai está melhor nos últimos 30 dias.")
    return avisos


def _com_media(jogador: Jogador) -> str:
    media = "sem jogos" if jogador.media is None else f"média {jogador.media:.1f}"
    if jogador.media_30_dias is not None:
        media += f", 30 dias {jogador.media_30_dias:.1f}"
    estado = (
        "" if jogador.estado == "ACTIVE" else f", {ESTADOS.get(jogador.estado, jogador.estado)}"
    )
    return f"{jogador.nome} ({media}{estado})"


def _situacao(contagem: ContagemDaEquipa) -> str:
    notas = []
    if contagem.ja_atingido:
        notas.append("limite já atingido, hoje não conta nada")
    elif contagem.a_mais:
        notas.append(f"PASSA POR {contagem.a_mais}")
    elif contagem.previstos == contagem.limite:
        notas.append("chega ao limite hoje")
    if contagem.fora:
        notas.append(f"{contagem.fora} fora")
    return ", ".join(notas)


def descrever_leitura(dia: int, momento: datetime) -> str:
    return f"Lido a {momento:%d/%m às %H:%M}. Dia {dia} da época na ESPN."


def _fora_a_titular(membro: JogadorDoPlantel) -> bool:
    return membro.titular and membro.jogador.estado == "OUT"


def _linha(lugar: str, jogador: Jogador, nota: str) -> str:
    media = "  -  " if jogador.media is None else f"{jogador.media:5.1f}"
    # Um estado novo aparece como a ESPN o escreve, em vez de ser escondido.
    estado = ESTADOS.get(jogador.estado, jogador.estado)
    notas = ", ".join(texto for texto in (estado, nota) if texto)
    texto = f"  {lugar:<5}{jogador.nome:<26}{'/'.join(jogador.posicoes):<10}{media}  {notas}"
    return texto.rstrip()
