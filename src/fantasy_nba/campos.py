"""Lê campos de uma resposta JSON. Um campo em falta ou de outro tipo dá erro, nunca 0."""

from decimal import Decimal

from fantasy_nba.erros import ErroResposta


def _campo(dados: object, caminho: tuple[str, ...]) -> object:
    atual = dados
    for posicao, nome in enumerate(caminho):
        if not isinstance(atual, dict) or nome not in atual:
            raise ErroResposta(f"falta o campo {'.'.join(caminho[: posicao + 1])}")
        atual = atual[nome]
    return atual


def _tipo_errado(caminho: tuple[str, ...], esperado: str) -> ErroResposta:
    return ErroResposta(f"o campo {'.'.join(caminho)} devia ser {esperado}")


def ler_objeto(dados: object, *caminho: str) -> dict[str, object]:
    valor = _campo(dados, caminho)
    if not isinstance(valor, dict):
        raise _tipo_errado(caminho, "um objeto")
    return valor


def ler_lista(dados: object, *caminho: str) -> list[object]:
    valor = _campo(dados, caminho)
    if not isinstance(valor, list):
        raise _tipo_errado(caminho, "uma lista")
    return valor


def ler_texto(dados: object, *caminho: str) -> str:
    valor = _campo(dados, caminho)
    if not isinstance(valor, str):
        raise _tipo_errado(caminho, "texto")
    return valor


def ler_booleano(dados: object, *caminho: str) -> bool:
    valor = _campo(dados, caminho)
    if not isinstance(valor, bool):
        raise _tipo_errado(caminho, "verdadeiro ou falso")
    return valor


def ler_inteiro(dados: object, *caminho: str) -> int:
    valor = _campo(dados, caminho)
    # Em Python, True também conta como int.
    if isinstance(valor, bool) or not isinstance(valor, int):
        raise _tipo_errado(caminho, "um número inteiro")
    return valor


def ler_decimal(dados: object, *caminho: str) -> Decimal:
    """Decimal evita os erros de arredondamento de somas como 0.1 + 0.2."""
    valor = _campo(dados, caminho)
    if isinstance(valor, bool) or not isinstance(valor, int | float):
        raise _tipo_errado(caminho, "um número")
    return Decimal(str(valor))


def tem_valor(dados: object, nome: str) -> bool:
    """Para os poucos campos que a ESPN omite, ou envia a null, em situações normais."""
    return isinstance(dados, dict) and dados.get(nome) is not None
