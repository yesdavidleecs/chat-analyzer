"""
Tests for langextract_app.io (path resolution and CSV read/write).
"""
import os
import tempfile
import unittest
from pathlib import Path

# Allow importing the package when running tests from project root
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from langextract_app import io


class TestIOPaths(unittest.TestCase):
    """Path resolution: project root, data dir, and subdirs."""

    def test_get_project_root_returns_directory_containing_src(self) -> None:
        root = io.get_project_root()
        self.assertIsInstance(root, Path)
        self.assertTrue(root.is_dir())
        self.assertTrue((root / "src").is_dir())
        self.assertTrue((root / "src" / "langextract_app").is_dir())

    def test_get_data_dir_default_is_project_root_data(self) -> None:
        root = io.get_project_root()
        data_dir = io.get_data_dir()
        self.assertEqual(data_dir, root / "data")

    def test_get_input_dir_under_data_dir(self) -> None:
        data = io.get_data_dir()
        self.assertEqual(io.get_input_dir(), data / "input")

    def test_get_chunks_dir_under_data_dir(self) -> None:
        data = io.get_data_dir()
        self.assertEqual(io.get_chunks_dir(), data / "chunks")

    def test_get_output_dir_under_data_dir(self) -> None:
        data = io.get_data_dir()
        self.assertEqual(io.get_output_dir(), data / "output")

class TestIOCsvReadWrite(unittest.TestCase):
    """CSV read/write: read_chat_csv, write_chunk_csv, write_text_only_csv."""

    def setUp(self) -> None:
        self.tmpdir = tempfile.mkdtemp()

    def tearDown(self) -> None:
        import shutil
        if os.path.isdir(self.tmpdir):
            shutil.rmtree(self.tmpdir, ignore_errors=True)

    def test_read_chat_csv_returns_header_and_rows(self) -> None:
        path = Path(self.tmpdir) / "chat.csv"
        path.write_text(
            "Date,User,Message\n"
            "2023-04-01 08:00:00,Alice,Hello\n"
            "2023-04-01 08:01:00,Bob,Hi there\n",
            encoding="utf-8",
        )
        header, rows = io.read_chat_csv(path)
        self.assertEqual(header, ["Date", "User", "Message"])
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0], ["2023-04-01 08:00:00", "Alice", "Hello"])
        self.assertEqual(rows[1], ["2023-04-01 08:01:00", "Bob", "Hi there"])

    def test_read_chat_csv_filters_short_rows(self) -> None:
        path = Path(self.tmpdir) / "chat.csv"
        path.write_text(
            "Date,User,Message\n"
            "2023-04-01 08:00:00,Alice,Hello\n"
            "bad\n"
            "2023-04-01 08:01:00,Bob,Hi\n",
            encoding="utf-8",
        )
        header, rows = io.read_chat_csv(path)
        self.assertEqual(header, ["Date", "User", "Message"])
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0][2], "Hello")
        self.assertEqual(rows[1][2], "Hi")

    def test_read_chat_csv_accepts_str_path(self) -> None:
        path = Path(self.tmpdir) / "chat.csv"
        path.write_text("Date,User,Message\n2023-04-01 08:00:00,A,B\n", encoding="utf-8")
        header, rows = io.read_chat_csv(str(path))
        self.assertEqual(header, ["Date", "User", "Message"])
        self.assertEqual(len(rows), 1)

    def test_write_chunk_csv_raises_when_parent_dir_missing(self) -> None:
        sub = Path(self.tmpdir) / "a" / "b"
        path = sub / "chunk.csv"
        self.assertFalse(sub.exists())
        with self.assertRaises(FileNotFoundError) as ctx:
            io.write_chunk_csv(
                path,
                ["Date", "User", "Message"],
                [["2023-04-01 08:00:00", "Alice", "Hello"]],
            )
        self.assertIn("Parent directory does not exist", str(ctx.exception))

    def test_write_chunk_csv_succeeds_when_parent_dir_exists(self) -> None:
        path = Path(self.tmpdir) / "chunk.csv"
        io.write_chunk_csv(
            path,
            ["Date", "User", "Message"],
            [["2023-04-01 08:00:00", "Alice", "Hello"]],
        )
        self.assertTrue(path.is_file())
        content = path.read_text(encoding="utf-8")
        self.assertIn("Date,User,Message", content)
        self.assertIn("2023-04-01 08:00:00,Alice,Hello", content)

    def test_write_chunk_csv_roundtrip(self) -> None:
        path = Path(self.tmpdir) / "chunk.csv"
        header = ["Date", "User", "Message"]
        rows = [
            ["2023-04-01 08:00:00", "Alice", "Hello"],
            ["2023-04-01 08:01:00", "Bob", "Hi"],
        ]
        io.write_chunk_csv(path, header, rows)
        read_header, read_rows = io.read_chat_csv(path)
        self.assertEqual(read_header, header)
        self.assertEqual(read_rows, rows)

    def test_write_text_only_csv_same_format_as_chunk(self) -> None:
        path = Path(self.tmpdir) / "text_only.csv"
        header = ["Date", "User", "Message"]
        rows = [["2023-04-01 08:00:00", "Alice", "Text only"]]
        io.write_text_only_csv(path, header, rows)
        read_header, read_rows = io.read_chat_csv(path)
        self.assertEqual(read_header, header)
        self.assertEqual(read_rows, rows)


if __name__ == "__main__":
    unittest.main()
