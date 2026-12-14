"""$0 web grounding via Wikipedia Action API and DuckDuckGo Instant Answer."""

from __future__ import annotations

import json
import re
import urllib.parse
import urllib.request
from typing import Any

_TAG_RE = re.compile(r"<[^>]+>")
_USER_AGENT = "o-openrouter-bot/1.0 (octl; +https://github.com/jeffureta/o-openrouter-bot)"


def _get_json(url: str, timeout: int = 8) -> dict[str, Any]:
    req = urllib.request.Request(url, headers={"User-Agent": _USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def search_web(query: str, limit: int = 3) -> list[dict[str, str]]:
    """Query Wikipedia and DuckDuckGo Instant Answer without API keys."""
    results: list[dict[str, str]] = []
    q_enc = urllib.parse.quote(query.strip())

    try:
        wiki_url = (
            "https://en.wikipedia.org/w/api.php"
            f"?action=query&list=search&srsearch={q_enc}&srlimit={limit}&format=json"
        )
        wiki_data = _get_json(wiki_url)
        for item in wiki_data.get("query", {}).get("search", [])[:limit]:
            title = str(item.get("title", "")).strip()
            snippet = _TAG_RE.sub("", str(item.get("snippet", ""))).strip()
            if title:
                page_url = f"https://en.wikipedia.org/wiki/{urllib.parse.quote(title.replace(' ', '_'))}"
                results.append({"source": "wikipedia", "title": title, "snippet": snippet, "url": page_url})
    except Exception:
        pass

    try:
        ddg_url = f"https://api.duckduckgo.com/?q={q_enc}&format=json&no_html=1&skip_disambig=1"
        ddg_data = _get_json(ddg_url)
        abstract = str(ddg_data.get("AbstractText", "")).strip()
        abstract_url = str(ddg_data.get("AbstractURL", "")).strip()
        heading = str(ddg_data.get("Heading", "")).strip() or query
        if abstract and abstract_url:
            results.append(
                {
                    "source": "duckduckgo",
                    "title": heading,
                    "snippet": abstract,
                    "url": abstract_url,
                }
            )
    except Exception:
        pass

    return results
