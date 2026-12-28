from pathlib import Path

import pytest

from fantasy_nba.cli import main


def test_sem_env_devolve_erro(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.chdir(tmp_path)

    assert main([]) == 1
    assert "não há .env" in capsys.readouterr().err


def test_env_completo_nao_mostra_segredos(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".env").write_text(
        "ESPN_LEAGUE_ID=123\nESPN_SEASON=2027\nESPN_S2='falso$x'\nSWID='{falso}'\n",
        encoding="utf-8",
    )

    assert main([]) == 0
    saida = capsys.readouterr()
    assert "Configuração completa" in saida.out
    assert "falso" not in saida.out + saida.err
