import pytest

from fantasy_nba.configuracao import ErroConfiguracao, criar_configuracao

VALIDOS = {
    "ESPN_LEAGUE_ID": "123",
    "ESPN_SEASON": "2027",
    "ESPN_S2": "cookie-falso",
    "SWID": "{swid-falso}",
}


def test_aceita_configuracao_completa() -> None:
    config = criar_configuracao(VALIDOS)

    assert (config.id_liga, config.epoca) == (123, 2027)
    assert (config.espn_s2, config.swid) == ("cookie-falso", "{swid-falso}")


def test_lista_todos_os_campos_em_falta() -> None:
    with pytest.raises(ErroConfiguracao) as erro:
        criar_configuracao({"ESPN_S2": "  ", "SWID": None})

    for nome in VALIDOS:
        assert f"{nome} está em falta" in str(erro.value)


@pytest.mark.parametrize(
    ("nome", "valor"),
    [("ESPN_LEAGUE_ID", "abc"), ("ESPN_SEASON", "2026-27"), ("SWID", "sem-chavetas")],
)
def test_recusa_valor_errado_sem_o_mostrar(nome: str, valor: str) -> None:
    with pytest.raises(ErroConfiguracao, match=nome) as erro:
        criar_configuracao({**VALIDOS, nome: valor})

    assert valor not in str(erro.value)


def test_imprimir_a_configuracao_nao_mostra_os_cookies() -> None:
    texto = repr(criar_configuracao(VALIDOS))

    assert "cookie-falso" not in texto
    assert "swid-falso" not in texto
