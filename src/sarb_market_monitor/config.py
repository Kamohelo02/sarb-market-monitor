"""Central, typed configuration. Non-secret settings only; secrets use secrets.py."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


@dataclass(frozen=True)
class Settings:
    app_env: str
    log_level: str
    sarb_base_url: str
    http_timeout_seconds: int
    bronze_path: Path
    key_vault_url: str | None
    store_path: Path = Path("data/silver/observations.db")
    watchlist_path: Path = Path("config/watchlist.json")


def load_settings(env_file: str | None = None) -> Settings:
    """Build Settings from environment variables (and a local .env if present).

    Real environment variables always win over values in the .env file.
    """
    load_dotenv(env_file, override=False)
    return Settings(
        app_env=os.getenv("APP_ENV", "local"),
        log_level=os.getenv("LOG_LEVEL", "INFO").upper(),
        sarb_base_url=os.getenv("SARB_BASE_URL", "https://custom.resbank.co.za/SarbWebApi").rstrip(
            "/"
        ),
        http_timeout_seconds=int(os.getenv("HTTP_TIMEOUT_SECONDS", "60")),
        bronze_path=Path(os.getenv("BRONZE_PATH", "data/bronze")),
        key_vault_url=os.getenv("KEY_VAULT_URL") or None,
        store_path=Path(os.getenv("STORE_PATH", "data/silver/observations.db")),
        watchlist_path=Path(os.getenv("WATCHLIST_PATH", "config/watchlist.json")),
    )
