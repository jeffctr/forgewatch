from functools import lru_cache

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Server
    host: str = "0.0.0.0"
    port: int = 9092
    reload: bool = False
    log_level: str = "INFO"

    # Database
    database_url: str = "sqlite:///./data/forgewatch.db"

    # Security
    api_secret_key: str = "change-me-in-production"

    # Printer bootstrap (comma-separated Moonraker hostnames for auto-discovery)
    printer_hosts: str = ""

    # Telegram
    telegram_bot_token: str = ""
    telegram_allowed_user_ids: str = ""

    # Optional Redis
    redis_url: str = ""

    # Snapshot & scheduler intervals (seconds)
    snapshot_interval_seconds: int = 60
    stalled_progress_threshold_minutes: int = 10
    temp_drift_threshold_celsius: float = 5.0
    temp_drift_duration_seconds: int = 120

    @field_validator("telegram_bot_token", mode="before")
    @classmethod
    def _strip(cls, v: str) -> str:
        return v.strip() if v else ""

    @property
    def printer_hosts_list(self) -> list[str]:
        return [h.strip() for h in self.printer_hosts.split(",") if h.strip()]

    @property
    def telegram_allowed_user_ids_list(self) -> list[int]:
        ids = []
        for part in self.telegram_allowed_user_ids.split(","):
            part = part.strip()
            if part.isdigit():
                ids.append(int(part))
        return ids

    @property
    def telegram_enabled(self) -> bool:
        return bool(self.telegram_bot_token)

    @property
    def redis_enabled(self) -> bool:
        return bool(self.redis_url)


@lru_cache
def get_settings() -> Settings:
    return Settings()
