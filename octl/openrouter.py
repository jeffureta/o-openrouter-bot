"""OpenRouter API client with strict $0 free-model routing and 15m catalog cache."""

from __future__ import annotations

import json
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

from octl import (
    AuthMissingError,
    CostPolicyBlockedError,
    ModelUnavailableError,
    NetworkError,
    RateLimitedError,
)
from octl.guard import OPENROUTER_FREE_ROUTER, ZeroCostGuard

OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"
CATALOG_TTL_SECONDS = 900  # 15 minutes


class OpenRouterClient:
    """Stdlib-only OpenRouter client enforcing ZeroCostGuard."""

    def __init__(
        self,
        api_key: str,
        base_url: str = OPENROUTER_BASE_URL,
        cache_path: Path | None = None,
        timeout: int = 30,
    ) -> None:
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self.cache_path = cache_path
        self.timeout = timeout

    def _headers(self) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://github.com/jeffureta/o-openrouter-bot",
            "X-Title": "O (o-openrouter-bot)",
        }

    def list_free_models(self, refresh: bool = False) -> list[dict[str, Any]]:
        """Fetch and rank $0 free models from OpenRouter, using a 15m local TTL cache."""
        if not refresh and self.cache_path and self.cache_path.exists():
            try:
                cached = json.loads(self.cache_path.read_text(encoding="utf-8"))
                if time.time() - float(cached.get("fetched_at", 0)) < CATALOG_TTL_SECONDS:
                    return ZeroCostGuard.rank_free_models(cached.get("data", []))
            except Exception:
                pass

        req = urllib.request.Request(
            f"{self.base_url}/models",
            headers={"User-Agent": "o-openrouter-bot/1.0"},
        )
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                payload = json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            raise NetworkError(f"OpenRouter catalog HTTP {exc.code}") from exc
        except Exception as exc:
            raise NetworkError(f"OpenRouter catalog network error: {exc}") from exc

        raw_models = payload.get("data", [])
        if self.cache_path:
            self.cache_path.parent.mkdir(parents=True, exist_ok=True)
            self.cache_path.write_text(
                json.dumps({"fetched_at": time.time(), "data": raw_models}),
                encoding="utf-8",
            )
        return ZeroCostGuard.rank_free_models(raw_models)

    def _post_chat(self, model_id: str, messages: list[dict[str, str]]) -> dict[str, Any]:
        ZeroCostGuard.validate_model_id(model_id)
        body = json.dumps({"model": model_id, "messages": messages}).encode("utf-8")
        req = urllib.request.Request(
            f"{self.base_url}/chat/completions",
            data=body,
            headers=self._headers(),
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=self.timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))

    def chat(
        self,
        messages: list[dict[str, str]],
        model: str | None = None,
    ) -> dict[str, Any]:
        """Send chat completion using openrouter/free primary + *:free fallback rotation."""
        if model:
            candidates = [ZeroCostGuard.validate_model_id(model)]
        else:
            candidates = [OPENROUTER_FREE_ROUTER]
            try:
                for entry in self.list_free_models():
                    mid = str(entry.get("id", ""))
                    if mid and mid not in candidates:
                        candidates.append(mid)
            except NetworkError:
                pass

        last_rate_limited = False
        last_unavailable = False
        for candidate in candidates[:6]:
            try:
                data = self._post_chat(candidate, messages)
                choices = data.get("choices") or []
                content = ""
                if choices:
                    content = str(choices[0].get("message", {}).get("content", "")).strip()
                return {
                    "model": str(data.get("model") or candidate),
                    "requested_model": candidate,
                    "content": content,
                    "usage": data.get("usage") or {},
                }
            except urllib.error.HTTPError as exc:
                if exc.code == 401:
                    raise AuthMissingError("OpenRouter rejected API key (HTTP 401).") from exc
                if exc.code in (402, 403):
                    raise CostPolicyBlockedError(
                        f"OpenRouter blocked request with HTTP {exc.code}; strictly $0 only."
                    ) from exc
                if exc.code == 429:
                    last_rate_limited = True
                    continue
                if exc.code in (404, 503):
                    last_unavailable = True
                    continue
                raise NetworkError(f"OpenRouter HTTP {exc.code}") from exc
            except Exception as exc:
                raise NetworkError(f"OpenRouter request failed: {exc}") from exc

        if last_rate_limited:
            raise RateLimitedError("All candidate OpenRouter free models returned HTTP 429.")
        if last_unavailable:
            raise ModelUnavailableError("No live OpenRouter free models available.")
        raise ModelUnavailableError("No OpenRouter free model candidates succeeded.")
