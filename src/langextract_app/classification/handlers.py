"""
Concrete classification handlers for chat message types.

Photo, video, call, and text handlers. Match patterns and record into context.
"""

import re
from typing import Any

from .chain import Handler


# ---------------------------------------------------------------------------
# Patterns
# ---------------------------------------------------------------------------

# "사진 N장" pattern: starts with "사진 ", ends with "장"
_PHOTO_COUNT_PATTERN = re.compile(r"^사진 .+장$")

# Call duration: HH:mm:ss with optional parts (e.g. 0:05, 1:23:45). At least one colon.
_CALL_DURATION_PATTERN = re.compile(r"^\d+(:\d+)(:\d+)?$")

# KakaoTalk call type messages (Korean)
VOICE_CALL_MSG = "보이스톡"
VIDEO_CALL_MSG = "페이스톡"


# ---------------------------------------------------------------------------
# Non-text handlers
# ---------------------------------------------------------------------------

class PhotoHandler(Handler):
    """Detects photo/image messages."""

    def _matches(self, row: list[str]) -> bool:
        msg = (row[2] or "").strip()
        return msg == "사진" or bool(_PHOTO_COUNT_PATTERN.match(msg))

    def _record(self, row: list[str], context: dict[str, Any]) -> None:
        date_key = (row[0] or "")[:10]
        context["by_date"][date_key]["photos_sent"] += 1
        context["totals"]["photos_sent"] += 1


class VideoHandler(Handler):
    """Detects video messages."""

    def _matches(self, row: list[str]) -> bool:
        return (row[2] or "").strip() == "동영상"

    def _record(self, row: list[str], context: dict[str, Any]) -> None:
        date_key = (row[0] or "")[:10]
        context["by_date"][date_key]["videos_sent"] += 1
        context["totals"]["videos_sent"] += 1


class CallHandler(Handler):
    """
    Unified handler for voice and video calls.
    Calls appear as two messages: a type ("보이스톡" or "페이스톡") and an ending duration (HH:mm:ss).
    The duration row is consumed but not counted.
    """

    def _matches(self, row: list[str]) -> bool:
        msg = (row[2] or "").strip()
        return (
            msg == VOICE_CALL_MSG
            or msg == VIDEO_CALL_MSG
            or bool(_CALL_DURATION_PATTERN.match(msg))
        )

    def _record(self, row: list[str], context: dict[str, Any]) -> None:
        msg = (row[2] or "").strip()
        if msg == VOICE_CALL_MSG:
            date_key = (row[0] or "")[:10]
            context["by_date"][date_key]["voice_calls"] += 1
            context["totals"]["voice_calls"] += 1
        elif msg == VIDEO_CALL_MSG:
            date_key = (row[0] or "")[:10]
            context["by_date"][date_key]["video_calls"] += 1
            context["totals"]["video_calls"] += 1
        # Duration row (HH:mm:ss): consume only, do not count


# ---------------------------------------------------------------------------
# Final handler: everything else is text
# ---------------------------------------------------------------------------

class TextMessageHandler(Handler):
    """Final handler: treats any remaining message as a regular text message."""

    def _matches(self, row: list[str]) -> bool:
        return True

    def _record(self, row: list[str], context: dict[str, Any]) -> None:
        date_key = (row[0] or "")[:10]
        context["by_date"][date_key]["text_messages"] += 1
        context["totals"]["text_messages"] += 1
        context["text_rows"].append(row)
