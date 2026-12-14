"""Credential and workspace path configuration for octl."""

from __future__ import annotations

import os
import stat
from pathlib import Path
from typing import Any

from octl import AuthMissingError

DEFAULT_OPENROUTER_KEY_PATH = Path.home() / ".config" / "octl" / "openrouter.key"
FALLBACK_OPENROUTER_KEY_PATH = Path.home() / ".config" / "metactl" / "openrouter.key"
DEFAULT_DATA_DIR = Path.cwd() / "data"


def get_db_path(data_dir: Path | None = None) -> Path:
    return (data_dir or DEFAULT_DATA_DIR) / "o.db"


def get_catalog_cache_path(data_dir: Path | None = None) -> Path:
    return (data_dir or DEFAULT_DATA_DIR) / "catalog_cache.json"


def check_key_permissions(key_path: Path) -> bool:
    """Return True if key_path exists and has 0600 permissions."""
    if not key_path.exists():
        return False
    return stat.S_IMODE(key_path.stat().st_mode) == 0o600


def _read_key_file(path: Path) -> str | None:
    if path.exists():
        val = path.read_text(encoding="utf-8").strip()
        if val:
            return val
    return None


def save_openrouter_api_key(api_key: str, key_path: Path | None = None) -> Path:
    """Atomically write OpenRouter API key with 0600 permissions."""
    cleaned = api_key.strip()
    if not cleaned:
        raise AuthMissingError("API key cannot be empty.")
    target = key_path or DEFAULT_OPENROUTER_KEY_PATH
    target.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = target.with_suffix(".tmp")
    tmp_path.write_text(cleaned + "\n", encoding="utf-8")
    os.chmod(tmp_path, 0o600)
    tmp_path.replace(target)
    return target


def load_openrouter_api_key(
    key_path: Path | None = None,
    fallback_key_path: Path | None = None,
) -> str:
    """Load OpenRouter API key from OPENROUTER_API_KEY, octl key, or metactl fallback."""
    env_key = os.environ.get("OPENROUTER_API_KEY", "").strip()
    if env_key:
        return env_key
    primary = key_path or DEFAULT_OPENROUTER_KEY_PATH
    primary_val = _read_key_file(primary)
    if primary_val:
        return primary_val
    fallback = fallback_key_path or FALLBACK_OPENROUTER_KEY_PATH
    fallback_val = _read_key_file(fallback)
    if fallback_val:
        return fallback_val
    raise AuthMissingError(
        "OpenRouter API key not found. Set OPENROUTER_API_KEY or run 'octl auth set'."
    )


def resolve_key_status(
    key_path: Path | None = None,
    fallback_key_path: Path | None = None,
) -> dict[str, Any]:
    """Return structured status of OpenRouter API key availability and source."""
    primary = key_path or DEFAULT_OPENROUTER_KEY_PATH
    fallback = fallback_key_path or FALLBACK_OPENROUTER_KEY_PATH
    if os.environ.get("OPENROUTER_API_KEY", "").strip():
        return {
            "configured": True,
            "source": "env",
            "key_path": str(primary),
            "permissions_0600": check_key_permissions(primary),
        }
    if _read_key_file(primary):
        return {
            "configured": True,
            "source": "octl",
            "key_path": str(primary),
            "permissions_0600": check_key_permissions(primary),
        }
    if _read_key_file(fallback):
        return {
            "configured": True,
            "source": "metactl_fallback",
            "key_path": str(fallback),
            "permissions_0600": check_key_permissions(fallback),
        }
    return {
        "configured": False,
        "source": "missing",
        "key_path": str(primary),
        "permissions_0600": False,
    }
