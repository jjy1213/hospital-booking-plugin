"""Environment-backed application configuration."""

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime settings. Values may be overridden through a local ``.env`` file."""

    app_env: str = "development"
    database_url: str = f"sqlite:///{Path(__file__).resolve().parents[2] / 'data' / 'hospital_booking.db'}"
    scheduler_enabled: bool = True
    scheduler_poll_seconds: int = 10

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    def ensure_runtime_directories(self) -> None:
        if self.database_url.startswith("sqlite:///"):
            database_path = self.database_url.removeprefix("sqlite:///")
            if database_path != ":memory:":
                Path(database_path).parent.mkdir(parents=True, exist_ok=True)


@lru_cache
def get_settings() -> Settings:
    return Settings()
