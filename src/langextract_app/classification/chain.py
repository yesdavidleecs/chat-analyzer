"""
Chain of Responsibility for chat message classification.

Core types: Handler base, context creation, summary extraction.
No concrete handlers here (or stubs only). No dependency on io or other app code.
"""

from abc import ABC, abstractmethod
from collections import defaultdict
from typing import Any


# ---------------------------------------------------------------------------
# Context: shared state passed through the chain (stats + text rows)
# ---------------------------------------------------------------------------

def make_context() -> dict[str, Any]:
    """
    Create a fresh context for one run.

    Returns a dict with:
      - by_date: defaultdict of counts per date (photos_sent, videos_sent, video_calls, voice_calls)
      - totals: same keys as each by_date entry
      - text_rows: list of rows classified as text
    """
    return {
        "by_date": defaultdict(lambda: {
            "photos_sent": 0,
            "videos_sent": 0,
            "video_calls": 0,
            "voice_calls": 0,
            "text_messages": 0,
        }),
        "totals": {
            "photos_sent": 0,
            "videos_sent": 0,
            "video_calls": 0,
            "voice_calls": 0,
            "text_messages": 0,
        },
        "text_rows": [],
    }


def context_to_summary(context: dict[str, Any]) -> dict[str, Any]:
    """
    Convert context to the required summary format (by_date + totals).
    Dates are sorted. Values are plain dicts (no defaultdict).
    Adds all_messages = photos_sent + videos_sent + video_calls + voice_calls + text_messages.
    """
    def _add_all_messages(d: dict[str, Any]) -> dict[str, Any]:
        out = dict(d)
        text_messages = out.get("text_messages", 0)
        out["all_messages"] = (
            out.get("photos_sent", 0) + out.get("videos_sent", 0)
            + out.get("video_calls", 0) + out.get("voice_calls", 0)
            + text_messages
        )
        if "text_messages" not in out:
            out["text_messages"] = text_messages
        return out

    by_date_raw = {k: dict(v) for k, v in sorted(context["by_date"].items())}
    by_date = {k: _add_all_messages(v) for k, v in by_date_raw.items()}
    totals = _add_all_messages(context["totals"])
    return {"by_date": by_date, "totals": totals}


# ---------------------------------------------------------------------------
# Base Handler (Chain of Responsibility)
# ---------------------------------------------------------------------------

class Handler(ABC):
    """Abstract base handler. Subclasses detect one category and pass rest to next."""

    def __init__(self) -> None:
        self._next: Handler | None = None

    def set_next(self, handler: "Handler") -> "Handler":
        """Chain this handler to the next. Returns the next handler for fluent chaining."""
        self._next = handler
        return handler

    def handle(self, row: list[str], context: dict[str, Any]) -> None:
        """
        Process one CSV row (date, user, message). Assumes len(row) >= 3.
        If this handler matches, record and return; otherwise pass to next.
        """
        if self._matches(row):
            self._record(row, context)
            return
        if self._next is not None:
            self._next.handle(row, context)

    @abstractmethod
    def _matches(self, row: list[str]) -> bool:
        """Return True if this row belongs to this handler's category. Override in subclasses."""
        ...

    def _record(self, row: list[str], context: dict[str, Any]) -> None:
        """Update context with one occurrence. Override in subclasses."""
        pass


# ---------------------------------------------------------------------------
# Stub handler (for testing / placeholder chain)
# ---------------------------------------------------------------------------

class StubHandler(Handler):
    """
    Stub handler: treats all rows as text.
    Use until concrete handlers (PhotoHandler, VideoHandler, etc.) are wired in.
    """

    def _matches(self, row: list[str]) -> bool:
        return True

    def _record(self, row: list[str], context: dict[str, Any]) -> None:
        context["text_rows"].append(row)


def build_chain() -> Handler:
    """Wire the handlers in order: Photo -> Video -> Call -> Text."""
    from .handlers import CallHandler, PhotoHandler, TextMessageHandler, VideoHandler

    photo = PhotoHandler()
    video = VideoHandler()
    call = CallHandler()
    text = TextMessageHandler()

    photo.set_next(video).set_next(call).set_next(text)
    return photo
