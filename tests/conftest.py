import json
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent.parent
FIXTURE = RAIZ / "public" / "fixtures" / "radar-exemplo.json"


@pytest.fixture(autouse=True)
def sem_banco_de_producao(monkeypatch):
    """Teste nunca fala com o Neon. O config lê a DATABASE_URL do .env quando é
    importado; apagar a variável de ambiente depois não basta."""
    from radar import config

    monkeypatch.setattr(config, "DATABASE_URL", None)
    monkeypatch.delenv("DATABASE_URL", raising=False)


@pytest.fixture
def exemplo() -> dict:
    return json.loads(FIXTURE.read_text(encoding="utf-8"))
