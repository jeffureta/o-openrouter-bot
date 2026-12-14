"""Unit tests for octl.cli."""

from __future__ import annotations

import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from octl import EXIT_COST_POLICY_BLOCKED, EXIT_OK
from octl.cli import main


class TestCLI(unittest.TestCase):
    def test_ask_mock_json(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            buf = io.StringIO()
            with patch("octl.cli.DEFAULT_DATA_DIR", Path(tmp)):
                with redirect_stdout(buf):
                    code = main(["ask", "What is the capital of Japan?", "--mock", "--json"])
            self.assertEqual(code, EXIT_OK)
            data = json.loads(buf.getvalue())
            self.assertEqual(data["model"], "openrouter/free")
            self.assertTrue(data["mock"])
            self.assertIn("What is the capital of Japan?", data["answer"])

    def test_ask_blocks_paid_model_with_exit_2(self) -> None:
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = main(["ask", "hi", "--model", "openai/gpt-4o", "--mock", "--json"])
        self.assertEqual(code, EXIT_COST_POLICY_BLOCKED)
        data = json.loads(buf.getvalue())
        self.assertEqual(data["error"], "COST_POLICY_BLOCKED")

    def test_doctor_json(self) -> None:
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = main(["doctor", "--json"])
        self.assertEqual(code, EXIT_OK)
        data = json.loads(buf.getvalue())
        self.assertIn("openrouter_key", data)
        self.assertEqual(data["policy"], "strictly_$0_openrouter_free")


if __name__ == "__main__":
    unittest.main()
