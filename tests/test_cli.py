import json
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from fantasy_nba import cli
from fantasy_nba.cli import main
from fantasy_nba.erros import ErroAcesso, SemAdversario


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


def _preparar_limite(monkeypatch: pytest.MonkeyPatch, tmp_path: Path, usados: int) -> None:
    """Liga gravada, em que todas as equipas NBA jogam hoje (dia 69, um domingo)."""
    dados = Path(__file__).parent / "dados"
    liga = json.loads((dados / "semana.json").read_text(encoding="utf-8"))
    liga["settings"] = json.loads((dados / "regras.json").read_text(encoding="utf-8"))["settings"]
    liga["settings"]["scheduleSettings"] = {"matchupPeriods": {str(n): [n] for n in range(1, 11)}}
    confronto = next(c for c in liga["schedule"] if c["matchupPeriodId"] == 10)
    confronto["home"]["cumulativeScore"]["statBySlot"]["15"]["value"] = usados

    inicio = datetime(2026, 10, 21, 0, tzinfo=UTC)
    jogos = {
        str(dia): [
            {
                "scoringPeriodId": dia,
                "date": int((inicio + timedelta(days=dia - 1)).timestamp() * 1000),
            }
        ]
        for dia in range(1, 70)
    }
    equipas = [
        {
            "id": numero,
            "proGamesByScoringPeriod": {
                dia: [{**jogo, "homeProTeamId": numero, "awayProTeamId": 99} for jogo in do_dia]
                for dia, do_dia in jogos.items()
            },
        }
        for numero in range(1, 31)
    ]
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".env").write_text(
        "ESPN_LEAGUE_ID=123\nESPN_SEASON=2027\nESPN_S2=falso\nSWID={dono-1}\n", encoding="utf-8"
    )
    monkeypatch.setattr(cli, "ler_liga", lambda *_: liga)
    monkeypatch.setattr(cli, "ler_calendario", lambda _: {"settings": {"proTeams": equipas}})
    # Um jogador que ninguém tem: os outros ficam com a média da época.
    desconhecido = {"id": 1, "fullName": "Ninguém", "proTeamId": 0, "stats": []}
    monkeypatch.setattr(cli, "ler_historicos", lambda *_: {"players": [{"player": desconhecido}]})


def test_limite_e_mensagem_quando_alguem_passa(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    _preparar_limite(monkeypatch, tmp_path, usados=32)

    # Há 7 titulares com jogo, e um deles (Doncic) está fora.
    assert main(["limite"]) == 0
    assert "PASSA POR 4, 1 fora" in capsys.readouterr().out
    assert main(["mensagem"]) == 0
    assert "32 usados + 6 titulares hoje = 38. *Passa por 4*" in capsys.readouterr().out


def test_mensagem_quando_ninguem_passa(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    _preparar_limite(monkeypatch, tmp_path, usados=22)

    assert main(["mensagem"]) == 0
    assert capsys.readouterr().out == "Hoje ninguém passa o limite. Não há nada para enviar.\n"


def test_plano_mostra_os_melhores_jogos_que_faltam(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    _preparar_limite(monkeypatch, tmp_path, usados=22)

    assert main(["plano"]) == 0
    ecra = capsys.readouterr().out
    assert "de 12 por usar" in ecra
    assert "Domingo 27/12" in ecra


def test_duelo_nao_conta_os_jogos_de_hoje_duas_vezes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    # Com o limite atingido, só ficam os pontos até ontem: os de hoje estão nos campos "Live".
    _preparar_limite(monkeypatch, tmp_path, usados=34)

    # A minha equipa gravada tem 752,85 até ontem e 926,10 com os de hoje.
    assert main(["duelo"]) == 0
    ecra = capsys.readouterr().out
    assert "Tu 753, adversário" in ecra
    assert "ainda contam como previsão" in ecra


def test_sem_adversario_o_aviso_continua_a_sair(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    _preparar_envio(monkeypatch, tmp_path)
    assert main(["aviso"]) == 0
    com_adversario = capsys.readouterr().out
    assert "**Duelo da semana" in com_adversario

    def sem_adversario(*_: object) -> None:
        raise SemAdversario("não tens adversário")

    monkeypatch.setattr(cli, "interpretar_confronto", sem_adversario)
    assert main(["aviso"]) == 0
    sem = capsys.readouterr().out
    assert "**Duelo" not in sem
    assert sem.split("\n")[0] == com_adversario.split("\n")[0]


def test_troca_respeita_os_intocaveis_e_guarda_a_sugestao(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    _preparar_limite(monkeypatch, tmp_path, usados=22)
    dados = Path(__file__).parent / "dados"
    livres = json.loads((dados / "livres.json").read_text(encoding="utf-8"))
    monkeypatch.setattr(cli, "ler_livres", lambda *_: livres)

    assert main(["troca"]) == 1
    assert "falta o intocaveis.txt" in capsys.readouterr().err

    liga = json.loads((dados / "semana.json").read_text(encoding="utf-8"))
    nomes = [
        [e["playerPoolEntry"]["player"]["fullName"] for e in equipa["roster"]["entries"]]
        for equipa in liga["teams"]
    ]
    minha = next(lista for lista in nomes if "Luka Doncic" in lista)
    outros = [nome for nome in minha if nome != "Brandon Ingram"]
    (tmp_path / "intocaveis.txt").write_text("\n".join(outros), encoding="utf-8")

    assert main(["troca"]) == 0
    ecra = capsys.readouterr().out
    assert "sai    Brandon Ingram" in ecra
    assert (tmp_path / "dados" / "sugestoes.jsonl").is_file()

    # Com toda a gente protegida, não sugere nada.
    (tmp_path / "intocaveis.txt").write_text("\n".join(minha), encoding="utf-8")
    assert main(["troca"]) == 0
    assert "Fica como estás" in capsys.readouterr().out


def _preparar_envio(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> list[str]:
    """Como no GitHub: sem .env, com os segredos no ambiente. Devolve o que seria enviado."""
    _preparar_limite(monkeypatch, tmp_path, usados=22)
    (tmp_path / ".env").unlink()
    segredos = {
        "ESPN_LEAGUE_ID": "123",
        "ESPN_SEASON": "2027",
        "ESPN_S2": "falso",
        "SWID": "{dono-1}",
        "DISCORD_WEBHOOK": "https://discord.com/api/webhooks/1/falso",
    }
    for nome, valor in segredos.items():
        monkeypatch.setenv(nome, valor)
    dados = Path(__file__).parent / "dados"
    livres = json.loads((dados / "livres.json").read_text(encoding="utf-8"))
    monkeypatch.setattr(cli, "ler_livres", lambda *_: livres)
    (tmp_path / "intocaveis.txt").write_text("", encoding="utf-8")
    enviados: list[str] = []
    monkeypatch.setattr(cli, "enviar", lambda _, texto: enviados.append(texto))
    return enviados


def test_aviso_so_envia_com_a_opcao(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    enviados = _preparar_envio(monkeypatch, tmp_path)

    assert main(["aviso"]) == 0
    assert enviados == []
    texto = capsys.readouterr().out.strip()

    assert main(["aviso", "--enviar"]) == 0
    assert enviados == [texto]
    # O registo do GitHub não mostra o que foi enviado.
    assert capsys.readouterr().out == "Aviso enviado.\n"


def test_falha_tambem_chega_ao_discord(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    enviados = _preparar_envio(monkeypatch, tmp_path)

    def recusar(*_: object) -> None:
        raise ErroAcesso("os cookies expiraram")

    monkeypatch.setattr(cli, "ler_liga", recusar)
    assert main(["aviso", "--enviar"]) == 1

    def rebentar(*_: object) -> None:
        raise KeyError("dados privados")

    monkeypatch.setattr(cli, "ler_liga", rebentar)
    with pytest.raises(KeyError):
        main(["aviso", "--enviar"])

    assert enviados == [
        "⚠️ O assistente falhou hoje: os cookies expiraram",
        "⚠️ O assistente falhou hoje: erro inesperado (KeyError)",
    ]


def test_enviar_so_serve_para_o_aviso() -> None:
    with pytest.raises(SystemExit):
        main(["semana", "--enviar"])
