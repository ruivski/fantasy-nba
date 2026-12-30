"""Comandos do terminal."""

import argparse
import io
import json
import os
import sys
from collections.abc import Mapping
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from dotenv import dotenv_values

from fantasy_nba.aviso import (
    GANHO_PARA_AVISAR,
    CincoDeHoje,
    comparar_cinco,
    escrever_aviso,
    preparar_acoes,
)
from fantasy_nba.calendario import (
    Calendario,
    dias_do_confronto,
    interpretar_calendario,
    interpretar_semanas_por_confronto,
)
from fantasy_nba.configuracao import Configuracao, ErroConfiguracao, criar_configuracao
from fantasy_nba.discord import ErroEnvio, enviar, validar_webhook
from fantasy_nba.duelo import Duelo, escrever_duelo, prever_lado, titulares_fora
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
from fantasy_nba.erros import ErroESPN, ErroResposta, SemAdversario
from fantasy_nba.espn import (
    ler_calendario,
    ler_historicos,
    ler_liga,
    ler_livres,
    ler_planteis_do_dia,
)
from fantasy_nba.exportar import montar_semana
from fantasy_nba.historico import Historico, interpretar_historicos
from fantasy_nba.intocaveis import interpretar_intocaveis, procurar_excecoes
from fantasy_nba.liga import (
    Confronto,
    JogadorDoPlantel,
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
from fantasy_nba.melhores import JogoEscolhido, JogoPossivel, escolher_melhores
from fantasy_nba.olheiro import escrever_olheiro, observar
from fantasy_nba.papel import Papeis
from fantasy_nba.previsao import prever_plantel
from fantasy_nba.prova import (
    dias_por_confronto,
    interpretar_confrontos_fechados,
    interpretar_planteis_do_dia,
    provar,
)
from fantasy_nba.registo import guardar_sugestao
from fantasy_nba.regras import REGRAS_ESPERADAS, Regras, comparar_regras, interpretar_regras
from fantasy_nba.trocas import Situacao, Troca, procurar_trocas

LIVRES_A_PEDIR = 100
LIVRES_A_MOSTRAR = 15
PEDIDOS_EM_PARALELO = 4
JOGADORES_COM_HISTORICO = 350  # apanha quase todos os que jogam 20 minutos ou mais
JOGADORES_POR_PEDIDO = 50
OUTRAS_TROCAS = 3
INTOCAVEIS = Path("intocaveis.txt")
SUGESTOES = Path("dados/sugestoes.jsonl")
MINHA_SEMANA = Path("web/src/minha-semana.json")  # o Git ignora: tem nomes da liga


def main(argumentos: list[str] | None = None) -> int:
    analisador = argparse.ArgumentParser(prog="fantasy")
    analisador.add_argument(
        "comando",
        nargs="?",
        default="config",
        choices=[
            "config",
            "regras",
            "semana",
            "limite",
            "mensagem",
            "plano",
            "troca",
            "duelo",
            "olheiro",
            "aviso",
            "exportar",
            "prova",
        ],
        help="config: valida o .env; regras: compara as regras da liga com as esperadas; "
        "semana: mostra o confronto, a minha equipa e os jogadores livres; "
        "limite: conta os jogos de cada equipa e compara com o máximo da semana; "
        "mensagem: texto para o grupo, se alguém for passar o limite; "
        "plano: os meus melhores jogos até ao fim da semana; "
        "troca: a melhor contratação de hoje, sem largar os do intocaveis.txt; "
        "duelo: quem deve ganhar a semana; "
        "olheiro: como correu a última noite aos meus jogadores; "
        "aviso: o que há a fazer hoje; com --enviar, manda para o Discord; "
        "exportar: escreve a minha semana para a página, só neste computador; "
        "prova: compara os nossos pontos com os da ESPN nos confrontos fechados",
    )
    analisador.add_argument("--enviar", action="store_true", help="envia o aviso para o Discord")
    # Um emoji no nome de uma equipa não pode parar o programa.
    if isinstance(sys.stdout, io.TextIOWrapper):
        sys.stdout.reconfigure(errors="replace")
    opcoes = analisador.parse_args(argumentos)
    comando = opcoes.comando
    if opcoes.enviar and comando != "aviso":
        analisador.error("--enviar só funciona com o comando aviso")
    try:
        if opcoes.enviar:
            return _enviar_aviso()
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
        if comando == "duelo":
            return _mostrar_duelo(config)
        if comando == "olheiro":
            return _mostrar_olheiro(config)
        if comando == "aviso":
            return _mostrar_aviso(config)
        if comando == "exportar":
            return _exportar(config)
        if comando == "prova":
            return _mostrar_prova(config)
    except ErroConfiguracao as erro:
        print(f"Erro na configuração: {erro}", file=sys.stderr)
        return 1
    except ErroESPN as erro:
        print(f"Erro na ESPN: {erro}", file=sys.stderr)
        return 1
    except ErroEnvio as erro:
        print(f"Erro no Discord: {erro}", file=sys.stderr)
        return 1
    print("Configuração completa. Ainda não foi testada na ESPN.")
    return 0


def _carregar_configuracao(caminho: Path) -> Configuracao:
    valores = _ler_valores(caminho)
    if "ESPN_LEAGUE_ID" not in valores and not caminho.is_file():
        raise ErroConfiguracao("não há .env nesta pasta. Copia o .env.example.")
    return criar_configuracao(valores)


def _ler_valores(caminho: Path) -> Mapping[str, str | None]:
    """Do .env no computador; no GitHub não há .env e vêm do ambiente."""
    if caminho.is_file():
        # interpolate=False: um "$" dentro de um cookie tem de ficar como está.
        return dotenv_values(caminho, interpolate=False)
    return os.environ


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
    duelo: Confronto | None  # None: sem adversário esta semana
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
    minha_equipa = encontrar_minha_equipa(liga, config.swid)
    try:
        duelo = interpretar_confronto(liga, equipas, minha_equipa)
    except SemAdversario:
        duelo = None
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
        minha_equipa=minha_equipa,
        duelo=duelo,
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


@dataclass(frozen=True)
class _Plano:
    plantel: tuple[JogadorDoPlantel, ...]
    papeis: Papeis
    jogos: list[JogoPossivel]
    escolhidos: list[JogoEscolhido]
    por_usar: int


def _fazer_plano(config: Configuracao, semana: _Semana) -> _Plano:
    return _planear(semana, semana.minha_equipa, _ler_papeis(config, semana))


def _planear(semana: _Semana, equipa: int, papeis: Papeis) -> _Plano:
    """Os melhores jogos que faltam a uma equipa, seja a minha ou a do adversário."""
    contagem = next(c for c in semana.contagens if c.equipa.id == equipa)
    plantel = contagem.equipa.plantel
    # Quem está no IR não pode jogar sem sair de lá primeiro.
    ativos = [membro for membro in plantel if membro.lugar != "IR"]
    jogos = prever_plantel(ativos, semana.calendario, semana.dias, semana.dia, papeis)
    por_usar = max(0, semana.limite - contagem.usados)
    escolhidos = escolher_melhores(jogos, semana.regras.lugares, por_usar)
    return _Plano(plantel, papeis, jogos, escolhidos, por_usar)


def _mostrar_plano(config: Configuracao) -> int:
    semana = _ler_semana(config)
    plano = _fazer_plano(config, semana)
    usados = {escolhido.jogo for escolhido in plano.escolhidos}
    de_fora = [jogo for jogo in plano.jogos if jogo not in usados and jogo.pontos > 0]
    print(descrever_plano(plano.escolhidos, de_fora, semana.calendario.data, plano.por_usar))
    print("\n" + descrever_leitura(semana.dia, semana.momento))
    return 0


def _procurar_trocas(
    config: Configuracao, semana: _Semana, plano: _Plano
) -> tuple[list[Troca], dict[int, str]]:
    """As trocas possíveis e os intocáveis que hoje podem sair. Guarda a melhor no registo."""
    if not INTOCAVEIS.is_file():
        raise ErroConfiguracao("falta o intocaveis.txt: um nome por linha, quem nunca se larga")
    texto = INTOCAVEIS.read_text(encoding="utf-8-sig")
    plantel, papeis = plano.plantel, plano.papeis
    intocaveis = interpretar_intocaveis(texto, [membro.jogador for membro in plantel])
    livres = interpretar_livres(ler_livres(config, semana.dia, LIVRES_A_PEDIR), config.epoca)
    situacao = Situacao(
        plantel=plantel,
        calendario=semana.calendario,
        dias=semana.dias,
        hoje=semana.dia,
        por_usar=plano.por_usar,
        lugares=semana.regras.lugares,
        maximo_postes=semana.regras.maximo_postes,
        papeis=papeis,
    )
    historicos = {m.jogador.id: h for m in plantel if (h := papeis.historico(m.jogador.id))}
    excecoes = procurar_excecoes(
        plantel, intocaveis, semana.regras.lugares, historicos, semana.calendario.data(semana.dia)
    )
    trocas = procurar_trocas(situacao, livres, intocaveis - excecoes.keys())
    melhor = trocas[0] if trocas else None
    guardar_sugestao(SUGESTOES, config.epoca, semana.confronto, semana.dia, melhor, semana.momento)
    return trocas, excecoes


def _mostrar_troca(config: Configuracao) -> int:
    semana = _ler_semana(config)
    plano = _fazer_plano(config, semana)
    trocas, excecoes = _procurar_trocas(config, semana, plano)
    print(descrever_trocas(trocas, semana.calendario.data, OUTRAS_TROCAS, excecoes, plano.papeis))
    print("\n" + descrever_leitura(semana.dia, semana.momento))
    return 0


def _calcular_duelo(semana: _Semana, confronto: Confronto, plano: _Plano, dele: _Plano) -> Duelo:
    meu, adversario = confronto.meu, confronto.adversario
    dias = tuple(dia for dia in semana.dias if dia >= semana.dia)
    return Duelo(
        meu=prever_lado(meu.pontos_ate_ontem, plano.escolhidos),
        adversario=prever_lado(adversario.pontos_ate_ontem, dele.escolhidos),
        dias=dias,
        fora=titulares_fora(dele.plantel, semana.calendario, dias),
        ja_ha_pontos_hoje=any(lado.pontos != lado.pontos_ate_ontem for lado in (meu, adversario)),
    )


def _ver_duelo(semana: _Semana, plano: _Plano) -> str | None:
    if semana.duelo is None:
        return None
    dele = _planear(semana, semana.duelo.adversario.equipa.id, plano.papeis)
    duelo = _calcular_duelo(semana, semana.duelo, plano, dele)
    return escrever_duelo(duelo, semana.calendario.data)


def _mostrar_duelo(config: Configuracao) -> int:
    semana = _ler_semana(config)
    print(_ver_duelo(semana, _fazer_plano(config, semana)) or "Esta semana não tens adversário.")
    print("\n" + descrever_leitura(semana.dia, semana.momento))
    return 0


def _ver_olheiro(semana: _Semana, plano: _Plano, trocas: list[Troca]) -> list[str]:
    ontem = semana.dia - 1
    historicos = [h for m in plano.plantel if (h := plano.papeis.historico(m.jogador.id))]
    linhas = escrever_olheiro(observar(historicos, ontem), trocas, GANHO_PARA_AVISAR, ontem)
    # Com a data: um aviso atrasado até de madrugada ainda fala da noite anterior.
    titulo = f"Olheiro: noite de {semana.calendario.data(ontem):%d/%m}"
    return [titulo, *linhas] if linhas else []


def _mostrar_olheiro(config: Configuracao) -> int:
    semana = _ler_semana(config)
    plano = _fazer_plano(config, semana)
    trocas, _ = _procurar_trocas(config, semana, plano)
    linhas = _ver_olheiro(semana, plano, trocas)
    print("\n".join(linhas) or "Na última noite não jogou ninguém teu com jogos suficientes.")
    print("\n" + descrever_leitura(semana.dia, semana.momento))
    return 0


def _ver_cinco(semana: _Semana, plano: _Plano) -> CincoDeHoje | None:
    return comparar_cinco(plano.plantel, plano.jogos, plano.escolhidos, semana.dia)


def _ver_limite(semana: _Semana) -> str | None:
    return escrever_mensagem_do_limite(
        semana.contagens, semana.confronto, semana.limite, semana.momento
    )


def _preparar_aviso(config: Configuracao) -> str | None:
    semana = _ler_semana(config)
    plano = _fazer_plano(config, semana)
    trocas, excecoes = _procurar_trocas(config, semana, plano)
    return escrever_aviso(
        melhor=trocas[0] if trocas else None,
        excecoes=excecoes,
        papeis=plano.papeis,
        cinco=_ver_cinco(semana, plano),
        mensagem_do_limite=_ver_limite(semana),
        primeiro_dia=semana.dia == semana.dias[0],
        olheiro=_ver_olheiro(semana, plano, trocas),
        duelo=_ver_duelo(semana, plano),
    )


def _mostrar_aviso(config: Configuracao) -> int:
    print(_preparar_aviso(config) or "Hoje não há nada a fazer. Não era enviada nenhuma mensagem.")
    return 0


def _exportar(config: Configuracao) -> int:
    if not MINHA_SEMANA.parent.is_dir():
        raise ErroConfiguracao(f"falta a pasta {MINHA_SEMANA.parent.as_posix()}")
    semana = _ler_semana(config)
    if semana.duelo is None:
        print("Esta semana não tens adversário: a página ainda não mostra semanas assim.")
        return 0
    plano = _fazer_plano(config, semana)
    trocas, excecoes = _procurar_trocas(config, semana, plano)
    dele = _planear(semana, semana.duelo.adversario.equipa.id, plano.papeis)
    dados = montar_semana(
        confronto=semana.duelo,
        duelo=_calcular_duelo(semana, semana.duelo, plano, dele),
        meus=plano.escolhidos,
        dele=dele.escolhidos,
        dias=semana.dias,
        hoje=semana.dia,
        calendario=semana.calendario,
        acoes=preparar_acoes(
            trocas[0] if trocas else None,
            excecoes,
            plano.papeis,
            _ver_cinco(semana, plano),
            _ver_limite(semana),
        ),
        olheiro=_ver_olheiro(semana, plano, trocas)[1:],  # sem o título: a página tem o seu
        contagens=semana.contagens,
        limite=semana.limite,
        momento=semana.momento,
    )
    texto = json.dumps(dados, ensure_ascii=False, indent=2) + "\n"
    MINHA_SEMANA.write_text(texto, encoding="utf-8", newline="\n")
    print(f"Escrito em {MINHA_SEMANA.as_posix()}. Para ver: npm --prefix web run dev")
    return 0


def _enviar_aviso() -> int:
    """Corre sem ninguém a ver: qualquer falha tem de chegar ao Discord."""
    webhook = validar_webhook(_ler_valores(Path(".env")).get("DISCORD_WEBHOOK"))
    try:
        aviso = _preparar_aviso(_carregar_configuracao(Path(".env")))
    except Exception as erro:
        conhecido = isinstance(erro, ErroConfiguracao | ErroESPN)
        # De um erro inesperado só vai o tipo: o texto podia ter dados privados.
        motivo = str(erro) if conhecido else f"erro inesperado ({type(erro).__name__})"
        enviar(webhook, f"⚠️ O assistente falhou hoje: {motivo}")
        raise
    if aviso is not None:
        enviar(webhook, aviso)
    # Não mostra o texto: os registos do GitHub podem um dia ser públicos.
    print("Aviso enviado." if aviso is not None else "Nada a enviar hoje.")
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
