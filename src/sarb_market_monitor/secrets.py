"""Secret lookup with a clear precedence order.

1. Environment variable (local development via .env, CI via GitHub secrets).
2. Azure Key Vault through Fabric's notebookutils (when running in Fabric).

Secrets are never logged, never defaulted, and never hardcoded.
"""

from __future__ import annotations

import os


class MissingSecretError(RuntimeError):
    """Raised when a required secret cannot be found in any provider."""


def _from_key_vault(vault_url: str, name: str) -> str | None:
    try:
        import notebookutils  # type: ignore[import-not-found]  # only exists inside Fabric
    except ImportError:
        return None
    try:
        return notebookutils.credentials.getSecret(vault_url, name)
    except Exception:  # noqa: BLE001 - provider errors vary; treated as "not found"
        return None


def get_secret(name: str, *, key_vault_url: str | None = None) -> str:
    """Return the secret called `name`, or raise MissingSecretError.

    `name` is the env var name (e.g. EXAMPLE_API_KEY). The Key Vault secret name is the
    same string lower-cased with underscores replaced by hyphens (Key Vault does not
    allow underscores), e.g. example-api-key.
    """
    value = os.getenv(name)
    if value:
        return value

    if key_vault_url:
        kv_name = name.lower().replace("_", "-")
        value = _from_key_vault(key_vault_url, kv_name)
        if value:
            return value

    raise MissingSecretError(
        f"Secret '{name}' not found in environment or Key Vault. "
        "Set it in .env (local) or add it to Key Vault (Fabric)."
    )
