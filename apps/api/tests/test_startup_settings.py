from pathlib import Path

import pytest
from pydantic import ValidationError

from flashcards_api.main import create_app
from flashcards_api.settings import Settings

DATABASE_URL = "postgresql://user:pass@db.internal:5432/flashcards"


@pytest.fixture
def valid_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ENVIRONMENT", "ci")
    monkeypatch.setenv("DATABASE_URL", DATABASE_URL)


@pytest.mark.usefixtures("valid_environment")
@pytest.mark.parametrize("name", ["environment", "database_url"])
def test_startup_fails_when_a_setting_is_missing(
    monkeypatch: pytest.MonkeyPatch, name: str
) -> None:
    monkeypatch.delenv(name.upper())

    with pytest.raises(ValidationError, match=rf"{name}\s+Field required"):
        create_app()


@pytest.mark.usefixtures("valid_environment")
def test_startup_fails_when_environment_is_unknown(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ENVIRONMENT", "prodution")

    with pytest.raises(ValidationError, match=r"environment\s+Input should be 'local'"):
        create_app()


@pytest.mark.usefixtures("valid_environment")
@pytest.mark.parametrize(
    "url",
    [
        "mysql://user:pass@localhost/flashcards",
        "postgresql://user:pass@localhost:not-a-port/flashcards",
        "not a url",
    ],
)
def test_startup_fails_when_database_url_is_not_postgres(
    monkeypatch: pytest.MonkeyPatch, url: str
) -> None:
    monkeypatch.setenv("DATABASE_URL", url)

    with pytest.raises(ValidationError, match=r"database_url\s+.*must be a PostgreSQL URL"):
        create_app()


def test_startup_reads_settings_from_dotenv_file(tmp_path: Path) -> None:
    (tmp_path / ".env").write_text(f"ENVIRONMENT=local\nDATABASE_URL={DATABASE_URL}\n")

    create_app()


@pytest.mark.usefixtures("valid_environment")
@pytest.mark.parametrize("name", ["ENVIRONMENT", "DATABASE_URL"])
def test_startup_error_does_not_reveal_setting_values(
    monkeypatch: pytest.MonkeyPatch, name: str
) -> None:
    monkeypatch.setenv(name, "a-secret-in-the-wrong-variable")

    with pytest.raises(ValidationError) as error:
        create_app()

    assert "a-secret-in-the-wrong-variable" not in str(error.value)


@pytest.mark.parametrize("scheme", ["postgres", "postgresql", "postgresql+psycopg"])
def test_database_url_always_selects_the_psycopg_driver(
    monkeypatch: pytest.MonkeyPatch, scheme: str
) -> None:
    monkeypatch.setenv("ENVIRONMENT", "ci")
    monkeypatch.setenv("DATABASE_URL", f"{scheme}://user:p%40ss@db.internal:5432/flashcards")

    url = Settings().database_url.get_secret_value()

    assert url == "postgresql+psycopg://user:p%40ss@db.internal:5432/flashcards"


@pytest.mark.usefixtures("valid_environment")
def test_settings_do_not_reveal_the_database_password() -> None:
    assert "pass@" not in repr(Settings())
