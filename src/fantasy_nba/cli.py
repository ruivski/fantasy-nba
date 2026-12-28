"""Comandos do terminal."""

import argparse
import io
import sys
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from dotenv import dotenv_values

from fantasy_nba.calendario import (
    Calendario,
    dias_do_confronto,
    interpretar_calendario,
    interpretar_semanas_por_confronto,
)
from fantasy_nba.configuracao import Configuracao, ErroConfiguracao, criar_configuracao
from fantasy_nba.ecra import (
    descrever_confronto,
    descrever_equipa,
    descrever_leitura,
    descrever_limite,
    descrever_livres,
    descrever_plano,
    descrever_prova,
    descrever_regras,
    descrever_trocas,
    escrever_mensagem_do_limite,
)
from fantasy_nba.erros import ErroESPN, ErroResposta
from fantasy_nba.espn import (
    ler_calendario,
    ler_historicos,
    ler_liga,
    ler_livres,
    ler_planteis_do_dia,
)
from fantasy_nba.historico import Historico, interpretar_historicos
from fantasy_nba.intocaveis import interpretar_intocaveis, procurar_excecoes
from fantasy_nba.liga import (
    encontrar_minha_equipa,
    interpretar_confronto,
    interpretar_confronto_atual,
    interpretar_dia,
    interpretar_equipas,
    interpretar_livres,
    interpretar_nomes,
)
from fantasy_nba.limite import (
    ContagemDaEquipa,
    calcular_limite,
    contar_jogos,
    interpretar_jogos_usados,
)
from fantasy_nba.melhores import escolher_melhores
from fantasy_nba.papel import Papeis
from fantasy_nba.previsao import prever_jogos
from fantasy_nba.prova import (
    dias_por_confronto,
    interpretar_confrontos_fechados,
    interpretar_planteis_do_dia,
    provar,
)
from fantasy_nba.registo import guardar_sugestao
from fantasy_nba.regras import REGRAS_ESPERADAS, Regras, comparar_regras, interpretar_regras
from fantasy_nba.trocas import Situacao, procurar_trocas

LIVRES_A_PEDIR = 100
LIVRES_A_MOSTRAR = 15
PEDIDOS_EM_PARALELO = 4
JOGADORES_COM_HISTORICO = 350  # apanha quase todos os que jogam 20 minutos ou mais
JOGADORES_POR_PEDIDO = 50
OUTRAS_TROCAS = 3
INTOCAVEIS = Path("intocaveis.txt")
SUGESTOES = Path("dados/sugestoes.jsonl")


def main(argumentos: list[str] | None = None) -> int:
    analisador = argparse.ArgumentParser(prog="fantasy")
    analisador.add_argument(
        "comando",
        nargs="?",
        default="config",
        choices=["config", "regras", "semana", "limite", "mensagem", "plano", "troca", "prova"],
        help="config: valida o .env; regras: compara as regras da liga com as esperadas; "
        "semana: mostra o confronto, a minha equipa e os jogadores livres; "
        "limite: conta os jogos de cada equipa e compara com o máximo da semana; "
        "mensagem: texto para o grupo, se alguém for passar o limite; "
        "plano: os meus melhores jogos até ao fim da semana; "
        "troca: a melhor contratação de hoje, sem largar os do intocaveis.txt; "
        "prova: compara os nossos pontos com os da ESPN nos confrontos fechados",
    )
    # Um emoji no nome de uma equipa não pode parar o programa.
    if isinstance(sys.stdout, io.TextIOWrapper):
        sys.stdout.reconfigure(errors="replace")
    comando = analisador.parse_args(argumentos).comando
    try:
        config = _carregar_configuracao(Path(".env"))
        if comando == "regras":
            return _mostrar_regras(config)
        if comando == "semana":
            return _mostrar_semana(config)
        if comando == "limite":
            return _mostrar_limite(config)
        if comando == "mensagem":
            return _mostrar_mensagem(config)
        if comando == "plano":
            return _mostrar_plano(config)
        if comando == "troca":
            return _mostrar_troca(config)
        if comando == "prova":
            return _mostrar_prova(config)
    except ErroConfiguracao as erro:
        print(f"Erro na configuração: {erro}", file=sys.stderr)
        return 1
    except ErroESPN as erro:
        print(f"Erro na ESPN: {erro}", file=sys.stderr)
        return 1
    print("Configuração completa. Ainda não foi testada na ESPN.")
    return 0


def _carregar_configuracao(caminho: Path) -> Configuracao:
    if not caminho.is_file():
        raise ErroConfiguracao("não há .env nesta pasta. Copia o .env.example.")
    # interpolate=False: um "$" dentro de um cookie tem de ficar como está.
    return criar_configuracao(dotenv_values(caminho, interpolate=False))


def _mostrar_regras(config: Configuracao) -> int:
    regras = interpretar_regras(ler_liga(config, ["mSettings"]))
    print(descrever_regras(regras))
    diferencas = comparar_regras(REGRAS_ESPERADAS, regras)
    if diferencas:
        print("\nAs regras da ESPN não são as esperadas:", file=sys.stderr)
        for diferenca in diferencas:
            print(f"- {diferenca}", file=sys.stderr)
        return 1
    print("\nTudo igual às regras copiadas da página da liga.")
    return 0


def _mostrar_semana(config: Configuracao) -> int:
    liga = ler_liga(config, ["mTeam", "mRoster", "mMatchupScore"])
    momento = datetime.now().astimezone()
    dia = interpretar_dia(liga)
    equipas = interpretar_equipas(liga, config.epoca)
    minha = encontrar_minha_equipa(liga, config.swid)
    confronto = interpretar_confronto(liga, equipas, minha)
    livres = interpretar_livres(ler_livres(config, dia, LIVRES_A_PEDIR), config.epoca)
    partes = [
        descrever_confronto(confronto),
        descrever_equipa(equipas[minha]),
        descrever_livres(livres, LIVRES_A_MOSTRAR),
        descrever_leitura(dia, momento),
    ]
    print("\n\n".join(partes))
    return 0


@dataclass(frozen=True)
class _Semana:
    contagens: list[ContagemDaEquipa]
    confronto: int
    limite: int
    dia: int
    dias: list[int]  # todos os dias do confronto
    calendario: Calendario
    regras: Regras
    minha_equipa: int
    momento: datetime


def _ler_semana(config: Configuracao) -> _Semana:
    liga = ler_liga(config, ["mTeam", "mRoster", "mMatchupScore", "mSettings"])
    momento = datetime.now().astimezone()
    calendario = interpretar_calendario(ler_calendario(config.epoca))
    dia = interpretar_dia(liga)
    confronto = interpretar_confronto_atual(liga)
    dias = dias_do_confronto(calendario, interpretar_semanas_por_confronto(liga), confronto)
    if dia not in dias:
        raise ErroResposta(f"o dia {dia} não pertence ao confronto {confronto}")
    regras = interpretar_regras(liga)
    limite = calcular_limite(calendario, dias, regras.jogos_por_semana)
    equipas = interpretar_equipas(liga, config.epoca)
    usados = interpretar_jogos_usados(liga, confronto)
    contagens = contar_jogos(equipas, usados, calendario, dia, limite)
    return _Semana(
        contagens=contagens,
        confronto=confronto,
        limite=limite,
        dia=dia,
        dias=dias,
        calendario=calendario,
        regras=regras,
        minha_equipa=encontrar_minha_equipa(liga, config.swid),
        momento=momento,
    )


def _mostrar_limite(config: Configuracao) -> int:
    hoje = _ler_semana(config)
    print(descrever_limite(hoje.contagens, hoje.confronto, hoje.limite))
    print("\n" + descrever_leitura(hoje.dia, hoje.momento))
    return 0


def _mostrar_mensagem(config: Configuracao) -> int:
    hoje = _ler_semana(config)
    mensagem = escrever_mensagem_do_limite(
        hoje.contagens, hoje.confronto, hoje.limite, hoje.momento
    )
    print(mensagem or "Hoje ninguém passa o limite. Não há nada para enviar.")
    return 0


def _ler_papeis(config: Configuracao, semana: _Semana) -> Papeis:
    blocos = range(0, JOGADORES_COM_HISTORICO, JOGADORES_POR_PEDIDO)
    with ThreadPoolExecutor(PEDIDOS_EM_PARALELO) as grupo:
        respostas = list(
            grupo.map(
                lambda desde: ler_historicos(config.epoca, desde, JOGADORES_POR_PEDIDO), blocos
            )
        )
    historicos: dict[int, Historico] = {}
    for resposta in respostas:
        historicos |= interpretar_historicos(resposta, config.epoca, semana.regras.pontos)
    return Papeis(historicos, semana.calendario, semana.dia)


def _mostrar_plano(config: Configuracao) -> int:
    semana = _ler_semana(config)
    minha = next(c for c in semana.contagens if c.equipa.id == semana.minha_equipa)
    # Quem está no IR não pode jogar sem sair de lá primeiro.
    jogadores = [m.jogador for m in minha.equipa.plantel if m.lugar != "IR"]
    papeis = _ler_papeis(config, semana)
    jogos = prever_jogos(jogadores, semana.calendario, semana.dias, semana.dia, papeis)
    por_usar = max(0, semana.limite - minha.usados)
    escolhidos = escolher_melhores(jogos, semana.regras.lugares, por_usar)
    usados = {escolhido.jogo for escolhido in escolhidos}
    de_fora = [jogo for jogo in jogos if jogo not in usados and jogo.pontos > 0]
    print(descrever_plano(escolhidos, de_fora, semana.calendario.data, por_usar))
    print("\n" + descrever_leitura(semana.dia, semana.momento))
    return 0


def _mostrar_troca(config: Configuracao) -> int:
    if not INTOCAVEIS.is_file():
        raise ErroConfiguracao("falta o intocaveis.txt: um nome por linha, quem nunca se larga")
    texto = INTOCAVEIS.read_text(encoding="utf-8-sig")
    semana = _ler_semana(config)
    minha = next(c for c in semana.contagens if c.equipa.id == semana.minha_equipa)
    plantel = minha.equipa.plantel
    intocaveis = interpretar_intocaveis(texto, [membro.jogador for membro in plantel])
    livres = interpretar_livres(ler_livres(config, semana.dia, LIVRES_A_PEDIR), config.epoca)
    papeis = _ler_papeis(config, semana)
    situacao = Situacao(
        plantel=plantel,
        calendario=semana.calendario,
        dias=semana.dias,
        hoje=semana.dia,
        por_usar=max(0, semana.limite - minha.usados),
        lugares=semana.regras.lugares,
        maximo_postes=semana.regras.maximo_postes,
        papeis=papeis,
    )
    historicos = {m.jogador.id: h for m in plantel if (h := papeis.historico(m.jogador.id))}
    excecoes = procurar_excecoes(
        plantel, intocaveis, semana.regras.lugares, historicos, semana.calendario.data(semana.dia)
    )
    trocas = procurar_trocas(situacao, livres, intocaveis - excecoes.keys())
    print(descrever_trocas(trocas, semana.calendario.data, OUTRAS_TROCAS, excecoes, papeis))
    print("\n" + descrever_leitura(semana.dia, semana.momento))
    melhor = trocas[0] if trocas else None
    guardar_sugestao(SUGESTOES, config.epoca, semana.confronto, semana.dia, melhor, semana.momento)
    return 0


def _mostrar_prova(config: Configuracao) -> int:
    liga = ler_liga(config, ["mTeam", "mMatchupScore", "mSettings"])
    nomes = interpretar_nomes(liga)
    # As regras vêm da ESPN: se mudarem, a prova usa as novas.
    pontos_por = interpretar_regras(liga).pontos
    confrontos = interpretar_confrontos_fechados(liga)
    dias = dias_por_confronto(confrontos)
    print(f"A ler {sum(map(len, dias.values()))} dias da ESPN...", flush=True)
    pedidos = [(numero, dia) for numero, seus_dias in dias.items() for dia in seus_dias]
    # Poucos de cada vez, para não sobrecarregar a ESPN. Um erro em qualquer dia para tudo.
    with ThreadPoolExecutor(PEDIDOS_EM_PARALELO) as grupo:
        respostas = list(grupo.map(lambda pedido: ler_planteis_do_dia(config, *pedido), pedidos))
    planteis = {
        dia: interpretar_planteis_do_dia(resposta, dia)
        for (_, dia), resposta in zip(pedidos, respostas, strict=True)
    }
    relatorio = provar(confrontos, planteis, pontos_por)
    print(descrever_prova(relatorio, len(dias), nomes))
    return 0 if relatorio.passou else 1
