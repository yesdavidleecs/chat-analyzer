"""
Chat CSV processor using Chain of Responsibility.

Separates text messages from non-text messages (photos, videos, voice/video calls)
and prints the non-text summary and text message count.
"""

import csv
import json
import re
from abc import ABC, abstractmethod
from collections import defaultdict
from pathlib import Path


# ---------------------------------------------------------------------------
# Context: shared state passed through the chain (stats + text rows)
# ---------------------------------------------------------------------------

def make_context():
    """Create a fresh context for one run: by_date counts, totals, text rows."""
    return {
        "by_date": defaultdict(lambda: {
            "photos_sent": 0,
            "videos_sent": 0,
            "video_calls": 0,
            "voice_calls": 0,
        }),
        "totals": {
            "photos_sent": 0,
            "videos_sent": 0,
            "video_calls": 0,
            "voice_calls": 0,
        },
        "text_rows": [],
    }


def context_to_summary(context):
    """Convert context to the required JSON summary format (by_date + totals)."""
    by_date = {k: dict(v) for k, v in sorted(context["by_date"].items())}
    return {"by_date": by_date, "totals": context["totals"]}


# ---------------------------------------------------------------------------
# Base Handler (Chain of Responsibility)
# ---------------------------------------------------------------------------

class Handler(ABC):
    """Abstract base handler. Subclasses detect one category and pass rest to next."""

    def __init__(self):
        self._next = None

    def set_next(self, handler: "Handler") -> "Handler":
        """Chain this handler to the next. Returns the next handler for fluent chaining."""
        self._next = handler
        return handler

    def handle(self, row: list, context: dict) -> None:
        """
        Process one CSV row (date, user, message).
        If this handler matches, record and return; otherwise pass to next.
        """
        if self._matches(row):
            self._record(row, context)
            return
        if self._next is not None:
            self._next.handle(row, context)

    @abstractmethod
    def _matches(self, row: list) -> bool:
        """Return True if this row belongs to this handler's category. Override in subclasses."""
        pass

    def _record(self, row: list, context: dict) -> None:
        """Update context with one occurrence. Override in subclasses."""
        pass


# ---------------------------------------------------------------------------
# Non-text handlers (placeholder detection logic)
# ---------------------------------------------------------------------------

# "사진 N장" pattern: starts with "사진 ", ends with "장"
_PHOTO_COUNT_PATTERN = re.compile(r"^사진 .+장$")


class PhotoHandler(Handler):
    """Detects photo/image messages."""

    def _matches(self, row: list) -> bool:
        msg = (row[2] or "").strip()
        return msg == "사진" or bool(_PHOTO_COUNT_PATTERN.match(msg))

    def _record(self, row: list, context: dict) -> None:
        date_key = (row[0] or "")[:10]
        context["by_date"][date_key]["photos_sent"] += 1
        context["totals"]["photos_sent"] += 1


class VideoHandler(Handler):
    """Detects video messages."""

    def _matches(self, row: list) -> bool:
        return row[2].strip() == "동영상"

    def _record(self, row: list, context: dict) -> None:
        date_key = (row[0] or "")[:10]
        context["by_date"][date_key]["videos_sent"] += 1
        context["totals"]["videos_sent"] += 1


# Call duration: HH:mm:ss with optional parts (e.g. 0:05, 1:23:45). At least one colon.
_CALL_DURATION_PATTERN = re.compile(r"^\d+(:\d+)(:\d+)?$")


class CallHandler(Handler):
    """
    Unified handler for voice and video calls.
    Calls appear as two messages: a type ("보이스톡" or "페이스톡") and an ending duration (HH:mm:ss).
    The duration row is consumed but not counted.
    """

    def _matches(self, row: list) -> bool:
        msg = (row[2] or "").strip()
        return (
            msg == "보이스톡"
            or msg == "페이스톡"
            or bool(_CALL_DURATION_PATTERN.match(msg))
        )

    def _record(self, row: list, context: dict) -> None:
        msg = (row[2] or "").strip()
        if msg == "보이스톡":
            date_key = (row[0] or "")[:10]
            context["by_date"][date_key]["voice_calls"] += 1
            context["totals"]["voice_calls"] += 1
        elif msg == "페이스톡":
            date_key = (row[0] or "")[:10]
            context["by_date"][date_key]["video_calls"] += 1
            context["totals"]["video_calls"] += 1
        # Duration row (HH:mm:ss): consume only, do not count


# ---------------------------------------------------------------------------
# Final handler: everything else is text
# ---------------------------------------------------------------------------

class TextMessageHandler(Handler):
    """Final handler: treats any remaining message as a regular text message."""

    def _matches(self, row: list) -> bool:
        # Always matches; no need to call next.
        return True

    def _record(self, row: list, context: dict) -> None:
        context["text_rows"].append(row)


# ---------------------------------------------------------------------------
# Chain setup and CSV processing
# ---------------------------------------------------------------------------

def build_chain() -> Handler:
    """Wire the handlers in order: Photo -> Video -> Call -> Text."""
    photo = PhotoHandler()
    video = VideoHandler()
    call = CallHandler()
    text = TextMessageHandler()

    photo.set_next(video).set_next(call).set_next(text)
    return photo


def process_csv(input_path: Path, encoding: str = "utf-8") -> None:
    """
    Read the chat CSV, run each row through the chain, then print the result.
    """
    chain = build_chain()
    context = make_context()

    with open(input_path, "r", encoding=encoding) as f:
        reader = csv.reader(f)
        next(reader)  # header
        for row in reader:
            if len(row) < 3:
                continue
            chain.handle(row, context)

    summary = context_to_summary(context)
    print(f"Processed: {input_path}")
    print(f"Text messages: {len(context['text_rows']):,}")
    print("\nNon-text summary:")
    print(json.dumps(summary, indent=2, ensure_ascii=False))


def main() -> None:
    """Wire the chain and process the chat CSV."""
    base = Path(__file__).resolve().parent
    input_path = base / "sample" / "chunks" / "chats_2023-04.csv"
    process_csv(input_path=input_path)


if __name__ == "__main__":
    main()
