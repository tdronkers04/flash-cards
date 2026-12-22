from pathlib import Path

import pytest


@pytest.fixture(autouse=True)
def isolate_from_developer_config(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.delenv("ENVIRONMENT", raising=False)
    monkeypatch.chdir(tmp_path)
