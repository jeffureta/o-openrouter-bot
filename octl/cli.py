"""Command-line interface for octl (OpenMausBot O)."""

from __future__ import annotations

import argparse
import getpass
import json
import sys
from pathlib import Path
from typing import Any

from octl import EXIT_ERROR, EXIT_OK, OctlError, __version__
from octl.config import (
    DEFAULT_DATA_DIR,
    get_catalog_cache_path,
    get_db_path,
    load_openrouter_api_key,
    resolve_key_status,
    save_openrouter_api_key,
)
from octl.guard import OPENROUTER_FREE_ROUTER, ZeroCostGuard
from octl.openrouter import OpenRouterClient
from octl.store import SessionStore
from octl.web_lookup import search_web

_SYSTEM_PROMPT = (
    "You are O, a crisp and direct general-information assistant. "
    "Lead with a direct, accurate answer, followed by concise supporting details only when helpful."
)


def _emit(payload: dict[str, Any], as_json: bool) -> None:
    if as_json:
        print(json.dumps(payload, indent=2))
    else:
        if "answer" in payload:
            print(payload["answer"])
        elif "error" in payload:
            print(f"[{payload['error']}] {payload['message']}", file=sys.stderr)
        else:
            print(json.dumps(payload, indent=2))


def _cmd_ask(args: argparse.Namespace) -> int:
    data_dir = Path(DEFAULT_DATA_DIR)
    store = SessionStore(get_db_path(data_dir))
    session_id = args.session or "default"

    if args.model:
        ZeroCostGuard.validate_model_id(args.model)

    web_results: list[dict[str, str]] = []
    if args.web:
        web_results = search_web(args.prompt)

    if args.mock:
        chosen = args.model or OPENROUTER_FREE_ROUTER
        answer = f"[mock:{chosen}] {args.prompt}"
        store.append_turn(session_id, "user", args.prompt, model=chosen)
        store.append_turn(session_id, "assistant", answer, model=chosen)
        _emit(
            {
                "answer": answer,
                "model": chosen,
                "session": session_id,
                "mock": True,
                "web_results": web_results,
            },
            args.json,
        )
        return EXIT_OK

    api_key = load_openrouter_api_key()
    client = OpenRouterClient(
        api_key=api_key,
        cache_path=get_catalog_cache_path(data_dir),
    )

    messages: list[dict[str, str]] = [{"role": "system", "content": _SYSTEM_PROMPT}]
    for turn in store.get_recent_turns(session_id, limit=6):
        messages.append({"role": str(turn["role"]), "content": str(turn["content"])})

    user_content = args.prompt
    if web_results:
        context_lines = [f"- {r['title']}: {r['snippet']} ({r['url']})" for r in web_results]
        user_content = f"{args.prompt}\n\nWeb context:\n" + "\n".join(context_lines)
    messages.append({"role": "user", "content": user_content})

    result = client.chat(messages, model=args.model)
    store.append_turn(session_id, "user", args.prompt, model=result["model"])
    store.append_turn(session_id, "assistant", result["content"], model=result["model"])

    _emit(
        {
            "answer": result["content"],
            "model": result["model"],
            "session": session_id,
            "mock": False,
            "web_results": web_results,
            "usage": result["usage"],
        },
        args.json,
    )
    return EXIT_OK


def _cmd_search(args: argparse.Namespace) -> int:
    results = search_web(args.query, limit=args.limit)
    _emit({"query": args.query, "results": results}, args.json)
    return EXIT_OK


def _cmd_models(args: argparse.Namespace) -> int:
    client = OpenRouterClient(
        api_key="",
        cache_path=get_catalog_cache_path(Path(DEFAULT_DATA_DIR)),
    )
    models = client.list_free_models(refresh=args.refresh)
    _emit(
        {
            "count": len(models),
            "models": [
                {"id": m.get("id"), "context_length": m.get("context_length")}
                for m in models[: args.limit]
            ],
        },
        args.json,
    )
    return EXIT_OK


def _cmd_doctor(args: argparse.Namespace) -> int:
    status = resolve_key_status()
    _emit(
        {
            "version": __version__,
            "policy": "strictly_$0_openrouter_free",
            "primary_model": OPENROUTER_FREE_ROUTER,
            "openrouter_key": status,
        },
        args.json,
    )
    return EXIT_OK


def _cmd_auth(args: argparse.Namespace) -> int:
    if args.auth_cmd == "status":
        _emit({"openrouter_key": resolve_key_status()}, args.json)
        return EXIT_OK
    if args.auth_cmd == "set":
        key = args.key or getpass.getpass("OpenRouter API key: ")
        path = save_openrouter_api_key(key)
        _emit({"saved": True, "path": str(path), "permissions": "0600"}, args.json)
        return EXIT_OK
    return EXIT_ERROR


def _cmd_history(args: argparse.Namespace) -> int:
    store = SessionStore(get_db_path(Path(DEFAULT_DATA_DIR)))
    turns = store.get_recent_turns(args.session or "default", limit=args.limit)
    _emit({"session": args.session or "default", "turns": turns}, args.json)
    return EXIT_OK


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="octl", description="Strictly $0 OpenRouter free-model CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    p_ask = sub.add_parser("ask", help="Ask O a question")
    p_ask.add_argument("prompt", help="Prompt text")
    p_ask.add_argument("--model", help="Specific *:free model or openrouter/free")
    p_ask.add_argument("--session", default="default", help="Session ID")
    p_ask.add_argument("--web", action="store_true", help="Include $0 Wikipedia + DuckDuckGo context")
    p_ask.add_argument("--mock", action="store_true", help="Offline deterministic mock response")
    p_ask.add_argument("--json", action="store_true", help="Emit JSON output")

    p_search = sub.add_parser("search", help="Run $0 Wikipedia + DuckDuckGo search")
    p_search.add_argument("query", help="Search query")
    p_search.add_argument("--limit", type=int, default=3)
    p_search.add_argument("--json", action="store_true")

    p_models = sub.add_parser("models", help="List ranked OpenRouter *:free models")
    p_models.add_argument("--refresh", action="store_true")
    p_models.add_argument("--limit", type=int, default=20)
    p_models.add_argument("--json", action="store_true")

    p_doctor = sub.add_parser("doctor", help="Check octl configuration and key status")
    p_doctor.add_argument("--json", action="store_true")

    p_auth = sub.add_parser("auth", help="Manage OpenRouter API key")
    auth_sub = p_auth.add_subparsers(dest="auth_cmd", required=True)
    p_auth_set = auth_sub.add_parser("set", help="Store OpenRouter API key (0600)")
    p_auth_set.add_argument("--key", help="API key (prompts securely if omitted)")
    p_auth_set.add_argument("--json", action="store_true")
    p_auth_status = auth_sub.add_parser("status", help="Show OpenRouter API key status")
    p_auth_status.add_argument("--json", action="store_true")

    p_hist = sub.add_parser("history", help="Show recent session turns")
    p_hist.add_argument("--session", default="default")
    p_hist.add_argument("--limit", type=int, default=10)
    p_hist.add_argument("--json", action="store_true")

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    as_json = bool(getattr(args, "json", False))
    try:
        if args.command == "ask":
            return _cmd_ask(args)
        if args.command == "search":
            return _cmd_search(args)
        if args.command == "models":
            return _cmd_models(args)
        if args.command == "doctor":
            return _cmd_doctor(args)
        if args.command == "auth":
            return _cmd_auth(args)
        if args.command == "history":
            return _cmd_history(args)
        return EXIT_ERROR
    except OctlError as exc:
        _emit(exc.to_dict(), as_json)
        return exc.exit_code


if __name__ == "__main__":
    raise SystemExit(main())
