"""O ficheiro da página: o mesmo formato do exemplo e os mesmos números do duelo."""

import json
import re
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
from test_cli import _preparar_envio

from fantasy_nba import cli
from fantasy_nba.cli import main
from fantasy_nba.erros import SemAdversario

EXEMPLO = Path(__file__).parents[1] / "web" / "src" / "exemplo.json"
DIAS = range(63, 70)  # os do confronto gravado; hoje é o 69


@pytest.fixture
def exportar(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Callable[[], Any]:
    _preparar_envio(monkeypatch, tmp_path)
    liga: Any = vars(cli)["ler_liga"]()  # a liga gravada
    confronto = next(c for c in liga["schedule"] if c["matchupPeriodId"] == 10)
    for lado in ("home", "away"):
        confronto[lado]["pointsByScoringPeriod"] = {str(dia): dia + 0.25 for dia in DIAS}
    (tmp_path / "web" / "src").mkdir(parents=True)

    def correr() -> Any:
        assert main(["exportar"]) == 0
        return json.loads((tmp_path / cli.MINHA_SEMANA).read_text(encoding="utf-8"))

    return correr


def _formato(valor: Any) -> Any:
    """Nomes e tipos dos campos. Numa lista, junta os formatos diferentes que lá houver."""
    if isinstance(valor, dict):
        return {nome: _formato(v) for nome, v in valor.items()}
    if isinstance(valor, list):
        return sorted({json.dumps(_formato(v), sort_keys=True) for v in valor})
    if isinstance(valor, int | float) and not isinstance(valor, bool):
        return "número"
    return type(valor).__name__


def test_tem_o_formato_do_exemplo(exportar: Callable[[], Any]) -> None:
    real, exemplo = exportar(), json.loads(EXEMPLO.read_text(encoding="utf-8"))

    assert _formato(real["duelo"]) == _formato(exemplo["duelo"])
    assert _formato(real["dias"]) == _formato(exemplo["dias"])
    assert _formato(real["limite"]) == _formato(exemplo["limite"])
    assert real.keys() == exemplo.keys()
    assert real["acoes"], "sem ações, o formato delas ficava por comparar"
    for acao in real["acoes"]:
        assert acao.keys() == exemplo["acoes"][0].keys()
    assert real["exemplo"] is False


def test_hoje_ainda_e_previsao(exportar: Callable[[], Any]) -> None:
    dias = exportar()["dias"]

    assert len(dias) == len(DIAS)
    assert all(dia["jogos"] is None for dia in dias[:-1])
    assert dias[0]["meus_pontos"] == 63.2
    # A ESPN já traz 69,25 pontos de hoje, a meio dos jogos.
    hoje = dias[-1]
    assert hoje["jogos"]["meus"]
    assert hoje["meus_pontos"] == pytest.approx(
        sum(jogo["pontos"] for jogo in hoje["jogos"]["meus"]), abs=1
    )


def test_os_totais_sao_os_do_duelo(
    exportar: Callable[[], Any], capsys: pytest.CaptureFixture[str]
) -> None:
    duelo = exportar()["duelo"]
    capsys.readouterr()

    assert main(["duelo"]) == 0
    totais = re.search(r"Tu (\d+), adversário (\d+)", capsys.readouterr().out)
    assert totais is not None
    assert [duelo["eu"]["total"], duelo["adversario"]["total"]] == [int(n) for n in totais.groups()]


def test_sem_adversario_nao_escreve_nada(
    exportar: Callable[[], Any],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    def sem_adversario(*_: object) -> None:
        raise SemAdversario("não tens adversário")

    monkeypatch.setattr(cli, "interpretar_confronto", sem_adversario)

    assert main(["exportar"]) == 0
    assert "não tens adversário" in capsys.readouterr().out
    assert not (tmp_path / cli.MINHA_SEMANA).exists()


def test_fora_da_pasta_do_projeto_da_erro(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    _preparar_envio(monkeypatch, tmp_path)

    assert main(["exportar"]) == 1
    assert "falta a pasta web/src" in capsys.readouterr().err


def test_o_exemplo_bate_certo() -> None:
    semana = json.loads(EXEMPLO.read_text(encoding="utf-8"))

    for lado, campo, jogos in (
        ("eu", "meus_pontos", "meus"),
        ("adversario", "pontos_dele", "dele"),
    ):
        assert sum(dia[campo] for dia in semana["dias"]) == semana["duelo"][lado]["total"]
        for dia in semana["dias"]:
            if dia["jogos"]:
                assert sum(jogo["pontos"] for jogo in dia["jogos"][jogos]) == dia[campo]
