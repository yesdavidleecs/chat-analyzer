"""
Tests for langextract_app.metrics.
"""
import json
import os
import shutil
import tempfile
import unittest
from pathlib import Path

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from langextract_app import io
from langextract_app.metrics import (
    process_chat_csv,
    process_rows,
    write_non_text_summary,
    write_text_only_csv,
)


def row(date: str, user: str, msg: str) -> list[str]:
    """Helper: [date, user, message]."""
    return [date, user, msg]


class TestProcessChatCsv(unittest.TestCase):
    """process_chat_csv: read CSV, run chain, return context."""

    def setUp(self) -> None:
        self.tmpdir = tempfile.mkdtemp()

    def tearDown(self) -> None:
        if os.path.isdir(self.tmpdir):
            shutil.rmtree(self.tmpdir, ignore_errors=True)

    def _write_csv(self, content: str) -> Path:
        path = Path(self.tmpdir) / "chat.csv"
        path.write_text(content, encoding="utf-8")
        return path

    def test_returns_context_with_required_keys(self) -> None:
        path = self._write_csv(
            "Date,User,Message\n"
            "2023-04-01 08:00:00,Alice,Hello\n"
        )
        ctx = process_chat_csv(path)
        self.assertIn("by_date", ctx)
        self.assertIn("totals", ctx)
        self.assertIn("text_rows", ctx)
        self.assertIn("header", ctx)

    def test_classifies_mixed_content(self) -> None:
        path = self._write_csv(
            "Date,User,Message\n"
            "2023-04-01 08:00:00,Alice,Hello\n"
            "2023-04-01 08:01:00,Bob,사진\n"
            "2023-04-01 08:02:00,Charlie,동영상\n"
            "2023-04-01 08:03:00,Dave,보이스톡\n"
        )
        ctx = process_chat_csv(path)
        self.assertEqual(ctx["totals"]["photos_sent"], 1)
        self.assertEqual(ctx["totals"]["videos_sent"], 1)
        self.assertEqual(ctx["totals"]["voice_calls"], 1)
        self.assertEqual(len(ctx["text_rows"]), 1)
        self.assertEqual(ctx["text_rows"][0][2], "Hello")

    def test_accepts_str_path(self) -> None:
        path = self._write_csv("Date,User,Message\n2023-04-01 08:00:00,A,B\n")
        ctx = process_chat_csv(str(path))
        self.assertEqual(len(ctx["text_rows"]), 1)

    def test_header_stored_in_context(self) -> None:
        path = self._write_csv("Date,User,Message\n2023-04-01 08:00:00,A,B\n")
        ctx = process_chat_csv(path)
        self.assertEqual(ctx["header"], ["Date", "User", "Message"])


class TestProcessRows(unittest.TestCase):
    """process_rows: run chain on header+rows, return context."""

    def test_produces_same_result_as_process_chat_csv(self) -> None:
        header = ["Date", "User", "Message"]
        rows = [
            row("2023-04-01 08:00:00", "Alice", "Hello"),
            row("2023-04-01 08:01:00", "Bob", "사진"),
        ]
        ctx = process_rows(header, rows)
        self.assertEqual(ctx["header"], header)
        self.assertEqual(ctx["totals"]["photos_sent"], 1)
        self.assertEqual(len(ctx["text_rows"]), 1)

    def test_empty_rows_produces_zero_totals(self) -> None:
        ctx = process_rows(["Date", "User", "Message"], [])
        self.assertEqual(ctx["totals"]["photos_sent"], 0)
        self.assertEqual(ctx["totals"]["videos_sent"], 0)
        self.assertEqual(len(ctx["text_rows"]), 0)


class TestWriteNonTextSummary(unittest.TestCase):
    """write_non_text_summary: write JSON summary."""

    def setUp(self) -> None:
        self.tmpdir = tempfile.mkdtemp()

    def tearDown(self) -> None:
        if os.path.isdir(self.tmpdir):
            shutil.rmtree(self.tmpdir, ignore_errors=True)

    def test_writes_valid_json(self) -> None:
        ctx = {"by_date": {}, "totals": {"photos_sent": 2, "videos_sent": 0, "video_calls": 0, "voice_calls": 0}}
        path = Path(self.tmpdir) / "summary.json"
        write_non_text_summary(ctx, path)
        self.assertTrue(path.is_file())
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        self.assertEqual(data["totals"]["photos_sent"], 2)

    def test_creates_parent_dir_if_missing(self) -> None:
        ctx = {"by_date": {}, "totals": {"photos_sent": 0, "videos_sent": 0, "video_calls": 0, "voice_calls": 0}}
        path = Path(self.tmpdir) / "nested" / "output" / "summary.json"
        self.assertFalse(path.parent.exists())
        write_non_text_summary(ctx, path)
        self.assertTrue(path.is_file())


class TestWriteTextOnlyCsv(unittest.TestCase):
    """write_text_only_csv: write text_rows to CSV."""

    def setUp(self) -> None:
        self.tmpdir = tempfile.mkdtemp()

    def tearDown(self) -> None:
        if os.path.isdir(self.tmpdir):
            shutil.rmtree(self.tmpdir, ignore_errors=True)

    def test_writes_text_rows_with_header(self) -> None:
        ctx = {
            "header": ["Date", "User", "Message"],
            "text_rows": [
                ["2023-04-01 08:00:00", "Alice", "Hello"],
                ["2023-04-02 09:00:00", "Bob", "Hi"],
            ],
        }
        path = Path(self.tmpdir) / "text.csv"
        write_text_only_csv(ctx, path)
        header, rows = io.read_chat_csv(path)
        self.assertEqual(header, ["Date", "User", "Message"])
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0][2], "Hello")

    def test_uses_default_header_when_missing(self) -> None:
        ctx = {"text_rows": [["2023-04-01", "A", "B"]]}
        path = Path(self.tmpdir) / "text.csv"
        write_text_only_csv(ctx, path)
        header, rows = io.read_chat_csv(path)
        self.assertEqual(header, ["Date", "User", "Message"])
        self.assertEqual(len(rows), 1)

    def test_empty_text_rows_writes_header_only(self) -> None:
        ctx = {"header": ["Date", "User", "Message"], "text_rows": []}
        path = Path(self.tmpdir) / "text.csv"
        write_text_only_csv(ctx, path)
        header, rows = io.read_chat_csv(path)
        self.assertEqual(header, ["Date", "User", "Message"])
        self.assertEqual(len(rows), 0)


class TestMetricsPipeline(unittest.TestCase):
    """Full pipeline: process -> write summary -> write text CSV."""

    def setUp(self) -> None:
        self.tmpdir = tempfile.mkdtemp()

    def tearDown(self) -> None:
        if os.path.isdir(self.tmpdir):
            shutil.rmtree(self.tmpdir, ignore_errors=True)

    def test_full_roundtrip(self) -> None:
        inp = Path(self.tmpdir) / "in.csv"
        inp.write_text(
            "Date,User,Message\n"
            "2023-04-01 08:00:00,Alice,Hello\n"
            "2023-04-01 08:01:00,Bob,사진\n"
            "2023-04-01 08:02:00,Charlie,Goodbye\n",
            encoding="utf-8",
        )
        out_dir = Path(self.tmpdir) / "output"
        summary_path = out_dir / "summary.json"
        text_path = out_dir / "text_only.csv"

        ctx = process_chat_csv(inp)
        write_non_text_summary(ctx, summary_path)
        write_text_only_csv(ctx, text_path)

        self.assertTrue(summary_path.is_file())
        with open(summary_path, encoding="utf-8") as f:
            summary = json.load(f)
        self.assertEqual(summary["totals"]["photos_sent"], 1)
        self.assertIn("text_messages", summary["by_date"]["2023-04-01"])
        self.assertIn("all_messages", summary["by_date"]["2023-04-01"])

        self.assertTrue(text_path.is_file())
        _, text_rows = io.read_chat_csv(text_path)
        self.assertEqual(len(text_rows), 2)  # Hello, Goodbye (not 사진)
