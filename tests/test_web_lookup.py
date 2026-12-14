"""Unit tests for octl.web_lookup ($0 Wikipedia + DuckDuckGo)."""

from __future__ import annotations

import json
import unittest
from unittest.mock import patch

from octl.web_lookup import search_web


class _FakeResponse:
    def __init__(self, payload: dict) -> None:
        self._data = json.dumps(payload).encode("utf-8")

    def read(self) -> bytes:
        return self._data

    def __enter__(self) -> _FakeResponse:
        return self

    def __exit__(self, *args: object) -> None:
        return None


class TestWebLookup(unittest.TestCase):
    def test_search_web_combines_wikipedia_and_ddg(self) -> None:
        wiki_payload = {
            "query": {
                "search": [
                    {"title": "Tokyo", "snippet": "Tokyo is the <span>capital</span> of Japan."}
                ]
            }
        }
        ddg_payload = {
            "Heading": "Tokyo",
            "AbstractText": "Capital of Japan.",
            "AbstractURL": "https://duckduckgo.com/Tokyo",
        }

        def _fake_urlopen(req, timeout=8):  # noqa: ANN001
            url = req.full_url if hasattr(req, "full_url") else str(req)
            if "wikipedia.org" in url:
                return _FakeResponse(wiki_payload)
            return _FakeResponse(ddg_payload)

        with patch("octl.web_lookup.urllib.request.urlopen", side_effect=_fake_urlopen):
            results = search_web("capital of Japan")

        self.assertEqual(len(results), 2)
        self.assertEqual(results[0]["source"], "wikipedia")
        self.assertIn("https://en.wikipedia.org/wiki/Tokyo", results[0]["url"])
        self.assertNotIn("<span>", results[0]["snippet"])
        self.assertEqual(results[1]["source"], "duckduckgo")


if __name__ == "__main__":
    unittest.main()
