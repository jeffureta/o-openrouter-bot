"""Lightweight SQLite WAL session memory for octl."""

from __future__ import annotations

import sqlite3
import time
from pathlib import Path
from typing import Any


class SessionStore:
    """Stores bounded conversation turns in a local SQLite WAL database."""

    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL;")
        return conn

    def _init_schema(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS turns (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id TEXT NOT NULL,
                    role TEXT NOT NULL,
                    content TEXT NOT NULL,
                    model TEXT,
                    created_at REAL NOT NULL
                )
                """
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_turns_session_id ON turns(session_id, id DESC)"
            )

    def append_turn(
        self, session_id: str, role: str, content: str, model: str | None = None
    ) -> None:
        with self._connect() as conn:
            conn.execute(
                "INSERT INTO turns (session_id, role, content, model, created_at) VALUES (?, ?, ?, ?, ?)",
                (session_id, role, content, model, time.time()),
            )

    def get_recent_turns(self, session_id: str, limit: int = 10) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT role, content, model, created_at
                FROM turns
                WHERE session_id = ?
                ORDER BY id DESC
                LIMIT ?
                """,
                (session_id, limit),
            ).fetchall()
        return [dict(r) for r in reversed(rows)]
