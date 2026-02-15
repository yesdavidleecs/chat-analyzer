"""
Metrics: run classification chain on chat CSV, produce non-text summary and optional text-only CSV.
Uses io and classification.
"""
import json
from pathlib import Path
from typing import Any

from . import io
from .classification import build_chain, context_to_summary, make_context


def process_chat_csv(
    path: Path | str,
    *,
    encoding: str = io.DEFAULT_ENCODING,
) -> dict[str, Any]:
    """
    Read a chat CSV, run the classification chain, return context.

    Context contains: by_date, totals, text_rows, header.
    """
    path = Path(path)
    header, rows = io.read_chat_csv(path, encoding=encoding)
    return process_rows(header, rows)


def process_rows(
    header: list[str],
    rows: list[list[str]],
) -> dict[str, Any]:
    """
    Run the classification chain on rows, return context.

    Context contains: by_date, totals, text_rows, header.
    """
    chain = build_chain()
    context = make_context()
    context["header"] = header

    for row in rows:
        chain.handle(row, context)

    return context


def write_non_text_summary(
    context: dict[str, Any],
    path: Path | str,
    *,
    indent: int = 2,
    ensure_ascii: bool = False,
) -> None:
    """Write the non-text summary (by_date + totals) as JSON."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    summary = context_to_summary(context)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=indent, ensure_ascii=ensure_ascii)


def write_text_only_csv(
    context: dict[str, Any],
    path: Path | str,
    *,
    encoding: str = io.DEFAULT_ENCODING,
) -> None:
    """Write text_rows from context to CSV. Uses context['header'] if present."""
    path = Path(path)
    header = context.get("header") or ["Date", "User", "Message"]
    rows = context.get("text_rows", [])
    io.write_text_only_csv(path, header, rows, encoding=encoding)
