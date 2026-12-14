"""Strict $0 OpenRouter free-model policy enforcement and deterministic ranking."""

from __future__ import annotations

import re
from typing import Any

from octl import CostPolicyBlockedError

_PARAM_RE = re.compile(r"(\d+(?:\.\d+)?)b\b", re.IGNORECASE)
_PRICING_FIELDS = ("prompt", "completion", "request", "image")
OPENROUTER_FREE_ROUTER = "openrouter/free"


class ZeroCostGuard:
    """Enforces that only $0 OpenRouter free models are used."""

    @staticmethod
    def validate_model_id(model_id: str) -> str:
        """Validate that model_id is 'openrouter/free' or '<provider>/<model>:free'."""
        cleaned = (model_id or "").strip()
        if cleaned == OPENROUTER_FREE_ROUTER:
            return cleaned
        if "/" in cleaned and cleaned.endswith(":free") and not cleaned.startswith(":free"):
            provider, rest = cleaned.split("/", 1)
            if provider and rest and rest != ":free":
                return cleaned
        raise CostPolicyBlockedError(
            f"Blocked model '{cleaned}': only 'openrouter/free' or '*:free' models are permitted.",
            details={"model": cleaned},
        )

    @staticmethod
    def validate_pricing(pricing: dict[str, Any] | None) -> None:
        """Verify all pricing fields in an OpenRouter model entry are zero."""
        if not pricing:
            return
        for field in _PRICING_FIELDS:
            if field not in pricing or pricing[field] is None:
                continue
            try:
                cost = float(pricing[field])
            except (TypeError, ValueError) as exc:
                raise CostPolicyBlockedError(
                    f"Blocked model with unparseable '{field}' pricing: {pricing[field]!r}",
                    details={"field": field, "value": pricing[field]},
                ) from exc
            if cost != 0.0:
                raise CostPolicyBlockedError(
                    f"Blocked non-zero '{field}' pricing ({cost}); strictly $0 only.",
                    details={"field": field, "cost": cost},
                )

    @classmethod
    def rank_free_models(cls, models: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """Filter to valid $0 free models and rank openrouter/free first, then by capability."""
        valid: list[dict[str, Any]] = []
        for entry in models:
            model_id = str(entry.get("id", ""))
            try:
                cls.validate_model_id(model_id)
                cls.validate_pricing(entry.get("pricing"))
            except CostPolicyBlockedError:
                continue
            valid.append(entry)

        def _sort_key(entry: dict[str, Any]) -> tuple[int, float, int, int, str]:
            mid = str(entry.get("id", "")).lower()
            if mid == OPENROUTER_FREE_ROUTER:
                return (0, 0.0, 0, 0, mid)
            match = _PARAM_RE.search(mid)
            params_b = float(match.group(1)) if match else 0.0
            is_instruct = 1 if ("instruct" in mid or "-it:" in mid) else 0
            ctx = int(entry.get("context_length") or 0)
            return (1, -params_b, -is_instruct, -ctx, mid)

        return sorted(valid, key=_sort_key)
