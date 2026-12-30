"""O ficheiro que a página lê, no formato de web/src/semana.ts. Sem rede.

As contas já vêm feitas: aqui só se arrumam, para a página nunca discordar do aviso.
"""

from collections.abc import Mapping, Sequence
from datetime import datetime
from decimal import Decimal

from fantasy_nba.aviso import Acao
from fantasy_nba.calendario import Calendario
from fantasy_nba.duelo import Duelo, LadoDoDuelo
from fantasy_nba.erros import ErroResposta
from fantasy_nba.liga import Confronto, Lado
from fantasy_nba.limite import ContagemDaEquipa
from fantasy_nba.melhores import JogoEscolhido


def montar_semana(
    *,
    confronto: Confronto,
    duelo: Duelo,
    meus: Sequence[JogoEscolhido],
    dele: Sequence[JogoEscolhido],
    dias: Sequence[int],
    hoje: int,
    calendario: Calendario,
    acoes: Sequence[Acao],
    olheiro: Sequence[str],
    contagens: Sequence[ContagemDaEquipa],
    limite: int,
    momento: datetime,
) -> dict[str, object]:
    feitos = [_ler_pontos_por_dia(lado) for lado in (confronto.meu, confronto.adversario)]
    return {
        "exemplo": False,
        "hoje": calendario.data(hoje).isoformat(),
        "lido_em": momento.strftime("%Y-%m-%dT%H:%M"),
        "duelo": {
            "eu": _descrever_lado(confronto.meu, duelo.meu),
            "adversario": _descrever_lado(confronto.adversario, duelo.adversario),
            "erro_medio": duelo.erro_tipico,
            "em_aberto": duelo.em_aberto,
        },
        "dias": [
            {
                "data": calendario.data(dia).isoformat(),
                # O dia de hoje já traz pontos a meio, mas aqui ainda conta como previsão.
                **(_dia_feito(dia, *feitos) if dia < hoje else _dia_por_jogar(dia, meus, dele)),
            }
            for dia in dias
        ],
        "acoes": [
            {"titulo": acao.titulo, "detalhes": list(acao.detalhes), "copiar": acao.copiar}
            for acao in acoes
        ],
        "olheiro": {"data": calendario.data(hoje - 1).isoformat(), "linhas": list(olheiro)}
        if olheiro
        else None,
        "limite": {
            "maximo": limite,
            "equipas": [
                {
                    "nome": contagem.equipa.nome,
                    "minha": contagem.equipa.id == confronto.meu.equipa.id,
                    "usados": contagem.usados,
                }
                for contagem in sorted(contagens, key=lambda contagem: -contagem.usados)
            ],
        },
    }


def _ler_pontos_por_dia(lado: Lado) -> Mapping[int, Decimal]:
    if lado.pontos_por_dia is None:
        raise ErroResposta("faltam os pontos de cada dia do confronto")
    return lado.pontos_por_dia


def _descrever_lado(lado: Lado, previsto: LadoDoDuelo) -> dict[str, object]:
    # Arredondado como no texto do duelo, para os números serem os mesmos.
    return {"nome": lado.equipa.nome, "total": round(previsto.total)}


def _dia_feito(
    dia: int, meus: Mapping[int, Decimal], dele: Mapping[int, Decimal]
) -> dict[str, object]:
    # Um dia sem jogos não vem na resposta.
    return {
        "meus_pontos": _numero(meus.get(dia, Decimal(0))),
        "pontos_dele": _numero(dele.get(dia, Decimal(0))),
        "jogos": None,
    }


def _dia_por_jogar(
    dia: int, meus: Sequence[JogoEscolhido], dele: Sequence[JogoEscolhido]
) -> dict[str, object]:
    return {
        "meus_pontos": _somar(dia, meus),
        "pontos_dele": _somar(dia, dele),
        "jogos": {"meus": _listar(dia, meus), "dele": _listar(dia, dele)},
    }


def _somar(dia: int, escolhidos: Sequence[JogoEscolhido]) -> float:
    return _numero(sum((e.jogo.pontos for e in escolhidos if e.jogo.dia == dia), Decimal(0)))


def _listar(dia: int, escolhidos: Sequence[JogoEscolhido]) -> list[dict[str, object]]:
    do_dia = sorted(
        (e.jogo for e in escolhidos if e.jogo.dia == dia), key=lambda jogo: -jogo.pontos
    )
    return [{"nome": jogo.nome, "pontos": _numero(jogo.pontos)} for jogo in do_dia]


def _numero(valor: Decimal) -> float:
    return float(round(valor, 1))
