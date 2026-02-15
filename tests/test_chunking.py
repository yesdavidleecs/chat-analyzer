"""
Tests for langextract_app.chunking.
"""
import os
import shutil
import tempfile
import unittest
from pathlib import Path

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from langextract_app import io
from langextract_app.chunking import chunk_by_year_month


class TestChunkByYearMonth(unittest.TestCase):
    """chunk_by_year_month: grouping, output, edge cases."""

    def setUp(self) -> None:
        self.tmpdir = tempfile.mkdtemp()

    def tearDown(self) -> None:
        if os.path.isdir(self.tmpdir):
            shutil.rmtree(self.tmpdir, ignore_errors=True)

    def _write_input(self, content: str) -> Path:
        path = Path(self.tmpdir) / "input.csv"
        path.write_text(content, encoding="utf-8")
        return path

    def test_single_month_produces_one_chunk(self) -> None:
        inp = self._write_input(
            "Date,User,Message\n"
            "2023-04-01 08:00:00,Alice,Hello\n"
            "2023-04-15 12:00:00,Bob,Hi\n"
        )
        out_dir = Path(self.tmpdir) / "chunks"

        written = chunk_by_year_month(inp, out_dir)

        self.assertEqual(len(written), 1)
        self.assertEqual(written[0].name, "chats_2023-04.csv")
        self.assertTrue(written[0].is_file())

        header, rows = io.read_chat_csv(written[0])
        self.assertEqual(header, ["Date", "User", "Message"])
        self.assertEqual(len(rows), 2)

    def test_multiple_months_produce_sorted_chunks(self) -> None:
        inp = self._write_input(
            "Date,User,Message\n"
            "2023-06-01 08:00:00,A,Msg1\n"
            "2023-04-01 08:00:00,B,Msg2\n"
            "2023-05-01 08:00:00,C,Msg3\n"
        )
        out_dir = Path(self.tmpdir) / "chunks"

        written = chunk_by_year_month(inp, out_dir)

        self.assertEqual(len(written), 3)
        self.assertEqual([p.name for p in written], [
            "chats_2023-04.csv",
            "chats_2023-05.csv",
            "chats_2023-06.csv",
        ])

    def test_skips_rows_with_short_date(self) -> None:
        inp = self._write_input(
            "Date,User,Message\n"
            "2023-04-01 08:00:00,Alice,Keep\n"
            ",Bob,Skip\n"
            "2023,Charlie,Skip\n"
            "2023-04-02 09:00:00,Dave,Keep\n"
        )
        out_dir = Path(self.tmpdir) / "chunks"

        written = chunk_by_year_month(inp, out_dir)

        self.assertEqual(len(written), 1)
        _, rows = io.read_chat_csv(written[0])
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0][2], "Keep")
        self.assertEqual(rows[1][2], "Keep")

    def test_creates_out_dir_if_missing(self) -> None:
        inp = self._write_input("Date,User,Message\n2023-04-01 08:00:00,A,B\n")
        out_dir = Path(self.tmpdir) / "new" / "nested" / "chunks"
        self.assertFalse(out_dir.exists())

        written = chunk_by_year_month(inp, out_dir)

        self.assertTrue(out_dir.is_dir())
        self.assertEqual(len(written), 1)
        self.assertTrue(written[0].is_file())

    def test_accepts_str_paths(self) -> None:
        inp = self._write_input("Date,User,Message\n2023-04-01 08:00:00,A,B\n")
        out_dir = str(Path(self.tmpdir) / "chunks")

        written = chunk_by_year_month(str(inp), out_dir)

        self.assertEqual(len(written), 1)
        self.assertEqual(written[0].name, "chats_2023-04.csv")

    def test_roundtrip_preserves_content(self) -> None:
        inp = self._write_input(
            "Date,User,Message\n"
            "2023-04-01 08:00:00,Alice,Hello\n"
            "2023-04-02 09:00:00,Bob,사진\n"
        )
        out_dir = Path(self.tmpdir) / "chunks"

        written = chunk_by_year_month(inp, out_dir)

        self.assertEqual(len(written), 1)
        header, rows = io.read_chat_csv(written[0])
        self.assertEqual(header, ["Date", "User", "Message"])
        self.assertEqual(rows[0], ["2023-04-01 08:00:00", "Alice", "Hello"])
        self.assertEqual(rows[1], ["2023-04-02 09:00:00", "Bob", "사진"])

    def test_empty_input_produces_no_chunks(self) -> None:
        inp = self._write_input("Date,User,Message\n")
        out_dir = Path(self.tmpdir) / "chunks"

        written = chunk_by_year_month(inp, out_dir)

        self.assertEqual(written, [])

    def test_all_invalid_dates_produces_no_chunks(self) -> None:
        inp = self._write_input(
            "Date,User,Message\n"
            ",A,B\n"
            "x,B,C\n"
        )
        out_dir = Path(self.tmpdir) / "chunks"

        written = chunk_by_year_month(inp, out_dir)

        self.assertEqual(written, [])


if __name__ == "__main__":
    unittest.main()
