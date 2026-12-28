import socket
from typing import NoReturn

import pytest


@pytest.fixture(autouse=True)
def sem_rede(monkeypatch: pytest.MonkeyPatch) -> None:
    """Se um teste tentar usar a rede, falha."""

    def proibido(*_: object, **__: object) -> NoReturn:
        raise AssertionError("os testes não podem usar a rede")

    monkeypatch.setattr(socket.socket, "connect", proibido)
    monkeypatch.setattr(socket, "getaddrinfo", proibido)
