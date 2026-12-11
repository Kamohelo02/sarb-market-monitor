from pathlib import Path

from sarb_market_monitor.config import load_settings


def test_defaults(monkeypatch):
    for var in ("APP_ENV", "BRONZE_PATH", "KEY_VAULT_URL", "SARB_BASE_URL"):
        monkeypatch.delenv(var, raising=False)
    s = load_settings(env_file="/nonexistent/.env")
    assert s.app_env == "local"
    assert s.bronze_path == Path("data/bronze")
    assert s.key_vault_url is None


def test_env_overrides_and_trailing_slash_trimmed(monkeypatch):
    monkeypatch.setenv("SARB_BASE_URL", "https://example.test/api/")
    monkeypatch.setenv("HTTP_TIMEOUT_SECONDS", "5")
    s = load_settings(env_file="/nonexistent/.env")
    assert s.sarb_base_url == "https://example.test/api"
    assert s.http_timeout_seconds == 5
