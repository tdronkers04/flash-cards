from pathlib import Path

import pytest
from pydantic import ValidationError

from flashcards_api.main import create_app


def test_startup_fails_when_environment_is_missing() -> None:
    with pytest.raises(ValidationError, match=r"environment\s+Field required"):
        create_app()


def test_startup_fails_when_environment_is_unknown(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ENVIRONMENT", "prodution")

    with pytest.raises(ValidationError, match=r"environment\s+Input should be 'local'"):
        create_app()


def test_startup_reads_environment_from_dotenv_file(tmp_path: Path) -> None:
    (tmp_path / ".env").write_text("ENVIRONMENT=local\n")

    create_app()


def test_startup_error_does_not_reveal_setting_values(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ENVIRONMENT", "a-secret-in-the-wrong-variable")

    with pytest.raises(ValidationError) as error:
        create_app()

    assert "a-secret-in-the-wrong-variable" not in str(error.value)
