"""
Chunk chat CSV by time (e.g. year-month).
Uses io for read/write.
"""
from pathlib import Path

from . import io


def chunk_by_year_month(
    csv_path: Path | str,
    out_dir: Path | str,
    *,
    encoding: str = io.DEFAULT_ENCODING,
) -> list[Path]:
    """
    Split a chat CSV into one file per year-month.

    Reads from csv_path, groups rows by date[:7] (YYYY-MM), writes each group
    to out_dir/chats_YYYY-MM.csv. Returns the list of written chunk paths.
    """
    csv_path = Path(csv_path)
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    header, rows = io.read_chat_csv(csv_path, encoding=encoding)

    chunks: dict[str, list[list[str]]] = {}
    for row in rows:
        date = (row[0] or "").strip()
        if len(date) < 7:  # need at least "YYYY-MM"
            continue
        year_month = date[:7]
        if year_month not in chunks:
            chunks[year_month] = []
        chunks[year_month].append(row)

    written: list[Path] = []
    for year_month in sorted(chunks.keys()):
        out_path = out_dir / f"chats_{year_month}.csv"
        io.write_chunk_csv(out_path, header, chunks[year_month], encoding=encoding)
        written.append(out_path)

    return written
