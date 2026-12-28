import json
from pathlib import Path

import pytest

from fantasy_nba import cli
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


def test_semana_mostra_confronto_equipa_e_livres(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    dados = Path(__file__).parent / "dados"
    semana = json.loads((dados / "semana.json").read_text(encoding="utf-8"))
    livres = json.loads((dados / "livres.json").read_text(encoding="utf-8"))
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".env").write_text(
        "ESPN_LEAGUE_ID=123\nESPN_SEASON=2027\nESPN_S2=falso\nSWID={dono-1}\n", encoding="utf-8"
    )
    monkeypatch.setattr(cli, "ler_liga", lambda *_: semana)
    monkeypatch.setattr(cli, "ler_livres", lambda *_: livres)

    assert main(["semana"]) == 0
    saida = capsys.readouterr().out
    assert "CONFRONTO 10" in saida
    assert "29 jogos (limite atingido)" in saida
    assert "A MINHA EQUIPA: Equipa 1" in saida
    assert any("Luka Doncic" in li and "fora, a titular!" in li for li in saida.splitlines())
    # Ordenados pela média, não pela ordem da ESPN.
    assert saida.index("Jalen Duren") < saida.index("Nickeil Alexander-Walker")
