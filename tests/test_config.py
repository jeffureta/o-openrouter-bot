"""Unit tests for octl.config."""

from __future__ import annotations

import os
import stat
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from octl import AuthMissingError
from octl.config import (
    load_openrouter_api_key,
    resolve_key_status,
    save_openrouter_api_key,
)


class TestConfig(unittest.TestCase):
    def test_save_and_load_key_with_0600_permissions(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            key_path = Path(tmp) / "octl" / "openrouter.key"
            saved = save_openrouter_api_key("sk-or-test-123", key_path=key_path)
            self.assertEqual(saved, key_path)
            self.assertEqual(stat.S_IMODE(key_path.stat().st_mode), 0o600)
            with patch.dict(os.environ, {}, clear=True):
                self.assertEqual(load_openrouter_api_key(key_path=key_path), "sk-or-test-123")

    def test_env_var_takes_precedence(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            key_path = Path(tmp) / "openrouter.key"
            save_openrouter_api_key("sk-or-file", key_path=key_path)
            with patch.dict(os.environ, {"OPENROUTER_API_KEY": "sk-or-env"}, clear=True):
                self.assertEqual(load_openrouter_api_key(key_path=key_path), "sk-or-env")
                status = resolve_key_status(key_path=key_path)
                self.assertTrue(status["configured"])
                self.assertEqual(status["source"], "env")

    def test_metactl_fallback_used_when_octl_key_missing(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            octl_path = Path(tmp) / "octl" / "openrouter.key"
            meta_path = Path(tmp) / "metactl" / "openrouter.key"
            meta_path.parent.mkdir(parents=True)
            meta_path.write_text("sk-or-meta\n", encoding="utf-8")
            with patch.dict(os.environ, {}, clear=True):
                self.assertEqual(
                    load_openrouter_api_key(key_path=octl_path, fallback_key_path=meta_path),
                    "sk-or-meta",
                )
                status = resolve_key_status(key_path=octl_path, fallback_key_path=meta_path)
                self.assertTrue(status["configured"])
                self.assertEqual(status["source"], "metactl_fallback")

    def test_missing_key_raises_auth_missing(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            octl_path = Path(tmp) / "missing1.key"
            meta_path = Path(tmp) / "missing2.key"
            with patch.dict(os.environ, {}, clear=True):
                with self.assertRaises(AuthMissingError):
                    load_openrouter_api_key(key_path=octl_path, fallback_key_path=meta_path)


if __name__ == "__main__":
    unittest.main()
