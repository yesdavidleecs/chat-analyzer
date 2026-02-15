"""
Tests for langextract_app.extraction.
"""
import os
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from langextract_app.extraction import load_transcript_from_csv, run_extraction


class TestLoadTranscriptFromCsv(unittest.TestCase):
    """load_transcript_from_csv: format CSV as 'User: Message' lines."""

    def setUp(self) -> None:
        self.tmpdir = tempfile.mkdtemp()

    def tearDown(self) -> None:
        if os.path.isdir(self.tmpdir):
            shutil.rmtree(self.tmpdir, ignore_errors=True)

    def _write_csv(self, content: str) -> Path:
        path = Path(self.tmpdir) / "chat.csv"
        path.write_text(content, encoding="utf-8")
        return path

    def test_formats_as_user_message_lines(self) -> None:
        path = self._write_csv(
            "Date,User,Message\n"
            "2023-04-01 08:00:00,Alice,Hello there\n"
            "2023-04-01 08:01:00,Bob,Hi Alice\n"
        )
        transcript = load_transcript_from_csv(path)
        self.assertEqual(
            transcript,
            "Alice: Hello there\nBob: Hi Alice",
        )

    def test_single_row(self) -> None:
        path = self._write_csv("Date,User,Message\n2023-04-01 08:00:00,A,B\n")
        transcript = load_transcript_from_csv(path)
        self.assertEqual(transcript, "A: B")

    def test_empty_csv_produces_empty_transcript(self) -> None:
        path = self._write_csv("Date,User,Message\n")
        transcript = load_transcript_from_csv(path)
        self.assertEqual(transcript, "")

    def test_accepts_str_path(self) -> None:
        path = self._write_csv("Date,User,Message\n2023-04-01 08:00:00,A,B\n")
        transcript = load_transcript_from_csv(str(path))
        self.assertEqual(transcript, "A: B")

    def test_handles_empty_or_whitespace_message(self) -> None:
        path = self._write_csv(
            "Date,User,Message\n"
            "2023-04-01 08:00:00,Alice,\n"
            "2023-04-01 08:01:00,Bob,  \n"
        )
        transcript = load_transcript_from_csv(path)
        self.assertEqual(transcript, "Alice: \nBob: ")

    def test_preserves_non_ascii(self) -> None:
        path = self._write_csv(
            "Date,User,Message\n"
            "2023-04-01 08:00:00,옘,안녕하세요\n"
            "2023-04-01 08:01:00,🐶,사진\n"
        )
        transcript = load_transcript_from_csv(path)
        self.assertIn("옘: 안녕하세요", transcript)
        self.assertIn("🐶: 사진", transcript)


class TestRunExtraction(unittest.TestCase):
    """run_extraction: calls lx.extract with correct args (mocked)."""

    @patch("langextract.extract")
    def test_calls_lx_extract_with_transcript_and_args(
        self, mock_extract: MagicMock
    ) -> None:
        mock_extract.return_value = MagicMock(extractions=[])

        result = run_extraction(
            transcript="Alice: Hello\nBob: Hi",
            prompt_description="Extract topics",
            examples=[],
            model_id="gemini-2.5-flash",
        )

        mock_extract.assert_called_once()
        call_kw = mock_extract.call_args[1]
        self.assertEqual(call_kw["text_or_documents"], "Alice: Hello\nBob: Hi")
        self.assertEqual(call_kw["prompt_description"], "Extract topics")
        self.assertEqual(call_kw["examples"], [])
        self.assertEqual(call_kw["model_id"], "gemini-2.5-flash")

    @patch("langextract.extract")
    def test_passes_through_kwargs(self, mock_extract: MagicMock) -> None:
        mock_extract.return_value = MagicMock(extractions=[])

        run_extraction(
            transcript="A: B",
            prompt_description="X",
            examples=[],
            language_model_params={"timeout": 60},
        )

        call_kw = mock_extract.call_args[1]
        self.assertEqual(call_kw.get("language_model_params"), {"timeout": 60})
