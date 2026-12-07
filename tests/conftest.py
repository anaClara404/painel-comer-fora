import json
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent.parent
FIXTURE = RAIZ / "public" / "fixtures" / "radar-exemplo.json"


@pytest.fixture
def exemplo() -> dict:
    return json.loads(FIXTURE.read_text(encoding="utf-8"))
