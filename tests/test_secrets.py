import pytest

from sarb_market_monitor import secrets


def test_env_wins(monkeypatch):
    monkeypatch.setenv("MY_KEY", "from-env")
    assert secrets.get_secret("MY_KEY") == "from-env"


def test_key_vault_fallback_uses_hyphenated_name(monkeypatch):
    monkeypatch.delenv("MY_KEY", raising=False)
    calls = {}

    def fake_kv(url, name):
        calls["args"] = (url, name)
        return "from-vault"

    monkeypatch.setattr(secrets, "_from_key_vault", fake_kv)
    assert secrets.get_secret("MY_KEY", key_vault_url="https://v.vault.azure.net/") == "from-vault"
    assert calls["args"] == ("https://v.vault.azure.net/", "my-key")


def test_missing_raises_without_leaking_value(monkeypatch):
    monkeypatch.delenv("MY_KEY", raising=False)
    with pytest.raises(secrets.MissingSecretError):
        secrets.get_secret("MY_KEY")
