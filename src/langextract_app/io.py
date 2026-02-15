"""
Centralized I/O and path resolution for chat CSV pipeline.
"""
from pathlib import Path
import csv
import logging
import os

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Path resolution
# ---------------------------------------------------------------------------

PROJECT_ROOT_ANCHOR = "pyproject.toml"

def get_project_root() -> Path:
    """Project root (directory containing the project anchor file)."""
    start = Path(__file__).resolve().parent
    for candidate in [start, *start.parents]:
        if (candidate / PROJECT_ROOT_ANCHOR).is_file():
            return candidate
    raise FileNotFoundError(
        f"Project root not found: no '{PROJECT_ROOT_ANCHOR}' in {start} or any parent"
    )

def get_data_dir() -> Path:
    return get_project_root() / "data"

def get_input_dir() -> Path:
    return get_data_dir() / "input"

def get_chunks_dir() -> Path:
    return get_data_dir() / "chunks"

def get_output_dir() -> Path:
    return get_data_dir() / "output"

# ---------------------------------------------------------------------------
# CSV read / write
# ---------------------------------------------------------------------------

DEFAULT_ENCODING = "utf-8"

def read_chat_csv(
    path: Path | str,
    *,
    encoding: str = DEFAULT_ENCODING,
) -> tuple[list[str], list[list[str]]]:
    """
    Read chat CSV. Returns (header, rows).
    Each row is [date, user, message]; caller can assume len(row) >= 3.
    """
    path = Path(path)
    with open(path, "r", encoding=encoding) as f:
        reader = csv.reader(f)
        header = next(reader)
        rows = [row for row in reader if len(row) >= 3]
    return header, rows

def write_chunk_csv(
    path: Path | str,
    header: list[str],
    rows: list[list[str]],
    *,
    encoding: str = DEFAULT_ENCODING,
) -> None:
    """Write a chunk CSV (e.g. one file per month). Parent directory must exist."""
    path = Path(path)
    if not path.parent.is_dir():
        logger.error("Cannot write CSV: parent directory does not exist: %s", path.parent)
        raise FileNotFoundError(f"Parent directory does not exist: {path.parent}")
    with open(path, "w", encoding=encoding, newline="") as f:
        writer = csv.writer(f)
        writer.writerow(header)
        writer.writerows(rows)

def write_text_only_csv(
    path: Path | str,
    header: list[str],
    rows: list[list[str]],
    *,
    encoding: str = DEFAULT_ENCODING,
) -> None:
    """Write text-only rows (same format as chunk CSV)."""
    write_chunk_csv(path, header, rows, encoding=encoding)
