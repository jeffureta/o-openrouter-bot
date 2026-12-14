"""Unit tests for octl.store (SQLite WAL session memory)."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from octl.store import SessionStore


class TestSessionStore(unittest.TestCase):
    def test_append_and_recent_turns_bounded(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            store = SessionStore(Path(tmp) / "o.db")
            store.append_turn("s1", "user", "hello", model="openrouter/free")
            store.append_turn("s1", "assistant", "hi there", model="openrouter/free")
            store.append_turn("s1", "user", "how are you?")
            turns = store.get_recent_turns("s1", limit=2)
            self.assertEqual(len(turns), 2)
            self.assertEqual([t["role"] for t in turns], ["assistant", "user"])
            self.assertEqual(turns[0]["content"], "hi there")
            self.assertEqual(turns[1]["content"], "how are you?")


if __name__ == "__main__":
    unittest.main()
