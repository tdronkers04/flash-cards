from typing import Annotated, ClassVar, Literal

from pydantic import AfterValidator, Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import make_url
from sqlalchemy.exc import ArgumentError

Environment = Literal["local", "ci", "preview", "production"]

POSTGRES_SCHEMES = {"postgres", "postgresql", "postgresql+psycopg"}


def select_psycopg_driver(value: SecretStr) -> SecretStr:
    try:
        url = make_url(value.get_secret_value())
    except (ArgumentError, ValueError):
        url = None
    if url is None or url.drivername not in POSTGRES_SCHEMES:
        raise ValueError("must be a PostgreSQL URL")
    psycopg_url = url.set(drivername="postgresql+psycopg")
    return SecretStr(psycopg_url.render_as_string(hide_password=False))


class Settings(BaseSettings):
    model_config: ClassVar[SettingsConfigDict] = SettingsConfigDict(
        env_file=".env", hide_input_in_errors=True
    )

    # Type checkers can't see that BaseSettings fills these from the environment; `default=...`
    # keeps them required at runtime while letting them accept `Settings()`.
    environment: Environment = Field(default=...)
    database_url: Annotated[SecretStr, AfterValidator(select_psycopg_driver)] = Field(default=...)
