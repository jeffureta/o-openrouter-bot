"""Unit tests for octl.openrouter (OpenRouterClient)."""

from __future__ import annotations

import io
import json
import tempfile
import unittest
import urllib.error
from pathlib import Path
from unittest.mock import patch

from octl import AuthMissingError, CostPolicyBlockedError, RateLimitedError
from octl.openrouter import OpenRouterClient


class _FakeResponse:
    def __init__(self, payload: dict) -> None:
        self._data = json.dumps(payload).encode("utf-8")

    def read(self) -> bytes:
        return self._data

    def __enter__(self) -> _FakeResponse:
        return self

    def __exit__(self, *args: object) -> None:
        return None


def _http_error(code: int, body: str = "{}") -> urllib.error.HTTPError:
    return urllib.error.HTTPError(
        url="https://openrouter.ai/api/v1/chat/completions",
        code=code,
        msg=f"HTTP {code}",
        hdrs=None,  # type: ignore[arg-type]
        fp=io.BytesIO(body.encode("utf-8")),
    )


class TestOpenRouterClient(unittest.TestCase):
    def test_chat_rotates_from_openrouter_free_to_fallback_on_429(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cache_path = Path(tmp) / "catalog_cache.json"
            client = OpenRouterClient(api_key="sk-or-test", cache_path=cache_path)
            catalog = [
                {"id": "openrouter/free", "pricing": {"prompt": "0", "completion": "0"}},
                {"id": "qwen/qwen3-8b:free", "pricing": {"prompt": "0", "completion": "0"}},
            ]
            with patch.object(client, "list_free_models", return_value=catalog):
                with patch(
                    "octl.openrouter.urllib.request.urlopen",
                    side_effect=[
                        _http_error(429),
                        _FakeResponse(
                            {
                                "model": "qwen/qwen3-8b:free",
                                "choices": [{"message": {"content": "Tokyo"}}],
                            }
                        ),
                    ],
                ):
                    result = client.chat([{"role": "user", "content": "Capital of Japan?"}])
            self.assertEqual(result["content"], "Tokyo")
            self.assertEqual(result["model"], "qwen/qwen3-8b:free")

    def test_chat_blocks_paid_model_override(self) -> None:
        client = OpenRouterClient(api_key="sk-or-test")
        with self.assertRaises(CostPolicyBlockedError):
            client.chat([{"role": "user", "content": "hi"}], model="openai/gpt-4o")

    def test_chat_maps_401_to_auth_missing(self) -> None:
        client = OpenRouterClient(api_key="sk-or-bad")
        with patch("octl.openrouter.urllib.request.urlopen", side_effect=_http_error(401)):
            with self.assertRaises(AuthMissingError):
                client.chat([{"role": "user", "content": "hi"}], model="openrouter/free")

    def test_chat_maps_402_to_cost_policy_blocked(self) -> None:
        client = OpenRouterClient(api_key="sk-or-bad")
        with patch("octl.openrouter.urllib.request.urlopen", side_effect=_http_error(402)):
            with self.assertRaises(CostPolicyBlockedError):
                client.chat([{"role": "user", "content": "hi"}], model="openrouter/free")

    def test_chat_raises_rate_limited_when_all_candidates_429(self) -> None:
        client = OpenRouterClient(api_key="sk-or-test")
        with patch("octl.openrouter.urllib.request.urlopen", side_effect=_http_error(429)):
            with self.assertRaises(RateLimitedError):
                client.chat([{"role": "user", "content": "hi"}], model="openrouter/free")


if __name__ == "__main__":
    unittest.main()
