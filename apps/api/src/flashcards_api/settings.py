from typing import ClassVar, Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

Environment = Literal["local", "ci", "preview", "production"]


class Settings(BaseSettings):
    model_config: ClassVar[SettingsConfigDict] = SettingsConfigDict(
        env_file=".env", hide_input_in_errors=True
    )

    # Type checkers can't see that BaseSettings fills this from the environment; `default=...`
    # keeps it required at runtime while letting them accept `Settings()`.
    environment: Environment = Field(default=...)
