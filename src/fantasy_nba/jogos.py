"""Lê as estatísticas de um jogo a partir da resposta da ESPN. Sem rede."""

from fantasy_nba.campos import ler_decimal
from fantasy_nba.erros import ErroResposta
from fantasy_nba.pontos import Estatisticas


def interpretar_estatisticas(dados: object) -> Estatisticas:
    """`dados` é o objeto `stats` da ESPN, em que cada chave é o número da estatística."""

    def contagem(numero: int) -> int:
        valor = ler_decimal(dados, str(numero))
        if valor != int(valor):
            raise ErroResposta(f"a estatística {numero} devia ser uma contagem, veio {valor}")
        return int(valor)

    try:
        return Estatisticas(
            pontos=contagem(0),
            desarmes=contagem(1),
            roubos=contagem(2),
            assistencias=contagem(3),
            ressaltos_ofensivos=contagem(4),
            ressaltos_defensivos=contagem(5),
            expulsoes=contagem(7),
            faltas_flagrantes=contagem(8),
            faltas_pessoais=contagem(9),
            faltas_tecnicas=contagem(10),
            perdas_de_bola=contagem(11),
            desqualificacoes=contagem(12),
            lancamentos_marcados=contagem(13),
            lancamentos_tentados=contagem(14),
            livres_marcados=contagem(15),
            livres_tentados=contagem(16),
            triplos_marcados=contagem(17),
            triplos_tentados=contagem(18),
            vitorias=contagem(43),
        )
    except ValueError as erro:
        raise ErroResposta(f"estatísticas impossíveis: {erro}") from erro
