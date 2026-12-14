"""Unit tests for octl.guard (ZeroCostGuard)."""

from __future__ import annotations

import unittest

from octl import CostPolicyBlockedError
from octl.guard import ZeroCostGuard


class TestZeroCostGuard(unittest.TestCase):
    def test_allows_openrouter_free_router(self) -> None:
        self.assertEqual(ZeroCostGuard.validate_model_id("openrouter/free"), "openrouter/free")

    def test_allows_provider_free_models(self) -> None:
        self.assertEqual(
            ZeroCostGuard.validate_model_id("meta-llama/llama-3.3-70b-instruct:free"),
            "meta-llama/llama-3.3-70b-instruct:free",
        )
        self.assertEqual(
            ZeroCostGuard.validate_model_id("google/gemma-3-27b-it:free"),
            "google/gemma-3-27b-it:free",
        )

    def test_blocks_paid_and_malformed_models(self) -> None:
        for bad in ("", "openai/gpt-4o", "anthropic/claude-3.5-sonnet", ":free", "free"):
            with self.subTest(model=bad):
                with self.assertRaises(CostPolicyBlockedError):
                    ZeroCostGuard.validate_model_id(bad)

    def test_validate_pricing_allows_zero_and_blocks_nonzero(self) -> None:
        ZeroCostGuard.validate_pricing({"prompt": "0", "completion": "0", "request": 0, "image": None})
        ZeroCostGuard.validate_pricing(None)
        with self.assertRaises(CostPolicyBlockedError):
            ZeroCostGuard.validate_pricing({"prompt": "0.0001", "completion": "0"})
        with self.assertRaises(CostPolicyBlockedError):
            ZeroCostGuard.validate_pricing({"prompt": "bad"})

    def test_rank_free_models_puts_openrouter_free_first_and_filters_paid(self) -> None:
        catalog = [
            {"id": "openai/gpt-4o", "pricing": {"prompt": "0.005"}, "context_length": 128000},
            {"id": "qwen/qwen3-8b:free", "pricing": {"prompt": "0", "completion": "0"}, "context_length": 32768},
            {"id": "meta-llama/llama-3.3-70b-instruct:free", "pricing": {"prompt": "0", "completion": "0"}, "context_length": 65536},
            {"id": "openrouter/free", "pricing": {"prompt": "0", "completion": "0"}, "context_length": 200000},
            {"id": "fake/nonzero:free", "pricing": {"prompt": "0.001"}, "context_length": 100000},
        ]
        ranked = ZeroCostGuard.rank_free_models(catalog)
        self.assertEqual(
            [m["id"] for m in ranked],
            [
                "openrouter/free",
                "meta-llama/llama-3.3-70b-instruct:free",
                "qwen/qwen3-8b:free",
            ],
        )


if __name__ == "__main__":
    unittest.main()
