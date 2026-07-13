from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


PROJECT_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    database_url: str = f"sqlite+pysqlite:///{(PROJECT_ROOT / 'backend' / 'debt_dashboard.db').as_posix()}"
    cors_origins: str = "http://localhost:5173"
    data_dir: str = str(PROJECT_ROOT / "data" / "input")
    seed_demo_history: bool = True

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    @property
    def cors_origin_list(self) -> list[str]:
        return [item.strip() for item in self.cors_origins.split(",") if item.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
