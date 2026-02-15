"""
Unit tests for classification chain and handlers.
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from langextract_app.classification.chain import (
    Handler,
    StubHandler,
    build_chain,
    context_to_summary,
    make_context,
)
from langextract_app.classification.handlers import (
    VIDEO_CALL_MSG,
    CallHandler,
    PhotoHandler,
    TextMessageHandler,
    VideoHandler,
)


def row(date: str, user: str, msg: str) -> list[str]:
    """Helper: [date, user, message]."""
    return [date, user, msg]


# ---------------------------------------------------------------------------
# make_context
# ---------------------------------------------------------------------------


class TestMakeContext(unittest.TestCase):
    def test_returns_dict_with_required_keys(self) -> None:
        ctx = make_context()
        self.assertIn("by_date", ctx)
        self.assertIn("totals", ctx)
        self.assertIn("text_rows", ctx)

    def test_totals_initialized_to_zero(self) -> None:
        ctx = make_context()
        self.assertEqual(ctx["totals"]["photos_sent"], 0)
        self.assertEqual(ctx["totals"]["videos_sent"], 0)
        self.assertEqual(ctx["totals"]["video_calls"], 0)
        self.assertEqual(ctx["totals"]["voice_calls"], 0)

    def test_text_rows_empty_list(self) -> None:
        ctx = make_context()
        self.assertEqual(ctx["text_rows"], [])

    def test_by_date_defaultdict_creates_on_access(self) -> None:
        ctx = make_context()
        ctx["by_date"]["2023-04-01"]["photos_sent"] = 1
        self.assertEqual(ctx["by_date"]["2023-04-01"]["photos_sent"], 1)
        self.assertEqual(ctx["by_date"]["2023-04-02"]["photos_sent"], 0)


# ---------------------------------------------------------------------------
# context_to_summary
# ---------------------------------------------------------------------------


class TestContextToSummary(unittest.TestCase):
    def test_empty_context_produces_empty_by_date_and_zero_totals(self) -> None:
        ctx = make_context()
        summary = context_to_summary(ctx)
        self.assertEqual(summary["by_date"], {})
        self.assertEqual(summary["totals"]["photos_sent"], 0)

    def test_sorts_dates(self) -> None:
        ctx = make_context()
        ctx["by_date"]["2023-04-02"]["photos_sent"] = 1
        ctx["by_date"]["2023-04-01"]["photos_sent"] = 2
        summary = context_to_summary(ctx)
        dates = list(summary["by_date"].keys())
        self.assertEqual(dates, ["2023-04-01", "2023-04-02"])

    def test_by_date_values_are_plain_dicts(self) -> None:
        ctx = make_context()
        ctx["by_date"]["2023-04-01"]["photos_sent"] = 3
        summary = context_to_summary(ctx)
        self.assertIsInstance(summary["by_date"]["2023-04-01"], dict)
        self.assertEqual(summary["by_date"]["2023-04-01"]["photos_sent"], 3)


# ---------------------------------------------------------------------------
# Handler base & StubHandler
# ---------------------------------------------------------------------------


class TestHandlerBase(unittest.TestCase):
    def test_set_next_returns_next_handler_for_fluent_chaining(self) -> None:
        first = StubHandler()
        second = StubHandler()
        result = first.set_next(second)
        self.assertIs(result, second)

    def test_handle_passes_to_next_when_no_match(self) -> None:
        """Custom handler that never matches; row should reach next."""
        class NeverMatchHandler(Handler):
            def _matches(self, row: list[str]) -> bool:
                return False

        never = NeverMatchHandler()
        stub = StubHandler()
        never.set_next(stub)

        ctx = make_context()
        never.handle(row("2023-04-01", "A", "hello"), ctx)

        self.assertEqual(len(ctx["text_rows"]), 1)
        self.assertEqual(ctx["text_rows"][0][2], "hello")


class TestStubHandler(unittest.TestCase):
    def test_matches_all_rows(self) -> None:
        h = StubHandler()
        self.assertTrue(h._matches(row("2023-04-01", "A", "anything")))

    def test_appends_to_text_rows(self) -> None:
        chain = StubHandler()
        ctx = make_context()
        chain.handle(row("2023-04-01", "Alice", "Hi"), ctx)
        chain.handle(row("2023-04-02", "Bob", "Bye"), ctx)
        self.assertEqual(len(ctx["text_rows"]), 2)
        self.assertEqual(ctx["text_rows"][0][2], "Hi")
        self.assertEqual(ctx["text_rows"][1][2], "Bye")


# ---------------------------------------------------------------------------
# PhotoHandler
# ---------------------------------------------------------------------------


class TestPhotoHandler(unittest.TestCase):
    def test_matches_single_photo(self) -> None:
        h = PhotoHandler()
        self.assertTrue(h._matches(row("2023-04-01", "A", "사진")))

    def test_matches_photo_count_pattern(self) -> None:
        h = PhotoHandler()
        self.assertTrue(h._matches(row("2023-04-01", "A", "사진 3장")))
        self.assertTrue(h._matches(row("2023-04-01", "A", "사진 10장")))

    def test_does_not_match_plain_text(self) -> None:
        h = PhotoHandler()
        self.assertFalse(h._matches(row("2023-04-01", "A", "Hello")))
        self.assertFalse(h._matches(row("2023-04-01", "A", "동영상")))

    def test_record_increments_photos_sent(self) -> None:
        chain = PhotoHandler()
        chain.set_next(StubHandler())  # fallback for non-photo
        ctx = make_context()
        chain.handle(row("2023-04-01 10:00", "Alice", "사진"), ctx)
        chain.handle(row("2023-04-01 11:00", "Bob", "사진 5장"), ctx)
        self.assertEqual(ctx["by_date"]["2023-04-01"]["photos_sent"], 2)
        self.assertEqual(ctx["totals"]["photos_sent"], 2)


# ---------------------------------------------------------------------------
# VideoHandler
# ---------------------------------------------------------------------------


class TestVideoHandler(unittest.TestCase):
    def test_matches_video(self) -> None:
        h = VideoHandler()
        self.assertTrue(h._matches(row("2023-04-01", "A", "동영상")))

    def test_does_not_match_photo_or_text(self) -> None:
        h = VideoHandler()
        self.assertFalse(h._matches(row("2023-04-01", "A", "사진")))
        self.assertFalse(h._matches(row("2023-04-01", "A", "Hello")))

    def test_record_increments_videos_sent(self) -> None:
        chain = VideoHandler()
        chain.set_next(StubHandler())
        ctx = make_context()
        chain.handle(row("2023-04-01 10:00", "Alice", "동영상"), ctx)
        self.assertEqual(ctx["totals"]["videos_sent"], 1)


# ---------------------------------------------------------------------------
# CallHandler
# ---------------------------------------------------------------------------


class TestCallHandler(unittest.TestCase):
    def test_matches_voice_call(self) -> None:
        h = CallHandler()
        self.assertTrue(h._matches(row("2023-04-01", "A", "보이스톡")))

    def test_matches_video_call(self) -> None:
        h = CallHandler()
        self.assertTrue(h._matches(row("2023-04-01", "A", VIDEO_CALL_MSG)))

    def test_matches_duration_format(self) -> None:
        h = CallHandler()
        self.assertTrue(h._matches(row("2023-04-01", "A", "0:05")))
        self.assertTrue(h._matches(row("2023-04-01", "A", "1:23:45")))

    def test_does_not_match_plain_text(self) -> None:
        h = CallHandler()
        self.assertFalse(h._matches(row("2023-04-01", "A", "Hello")))

    def test_voice_call_counted(self) -> None:
        chain = CallHandler()
        chain.set_next(StubHandler())
        ctx = make_context()
        chain.handle(row("2023-04-01 10:00", "Alice", "보이스톡"), ctx)
        chain.handle(row("2023-04-01 10:01", "Bob", "보이스톡"), ctx)
        self.assertEqual(ctx["totals"]["voice_calls"], 2)

    def test_video_call_counted(self) -> None:
        chain = CallHandler()
        chain.set_next(StubHandler())
        ctx = make_context()
        chain.handle(row("2023-04-01 10:00", "Alice", VIDEO_CALL_MSG), ctx)
        self.assertEqual(ctx["totals"]["video_calls"], 1)

    def test_duration_row_consumed_but_not_counted(self) -> None:
        chain = CallHandler()
        chain.set_next(StubHandler())
        ctx = make_context()
        chain.handle(row("2023-04-01 10:00", "Alice", "0:05"), ctx)
        self.assertEqual(ctx["totals"]["voice_calls"], 0)
        self.assertEqual(ctx["totals"]["video_calls"], 0)
        # Duration is consumed (not passed to TextMessageHandler)
        self.assertEqual(len(ctx["text_rows"]), 0)


# ---------------------------------------------------------------------------
# TextMessageHandler
# ---------------------------------------------------------------------------


class TestTextMessageHandler(unittest.TestCase):
    def test_always_matches(self) -> None:
        h = TextMessageHandler()
        self.assertTrue(h._matches(row("2023-04-01", "A", "anything")))

    def test_appends_to_text_rows(self) -> None:
        chain = TextMessageHandler()
        ctx = make_context()
        chain.handle(row("2023-04-01", "Alice", "Hello"), ctx)
        self.assertEqual(len(ctx["text_rows"]), 1)
        self.assertEqual(ctx["text_rows"][0][2], "Hello")


# ---------------------------------------------------------------------------
# build_chain integration
# ---------------------------------------------------------------------------


class TestBuildChainIntegration(unittest.TestCase):
    """Full chain: Photo -> Video -> Call -> Text."""

    def test_classifies_all_types_correctly(self) -> None:
        chain = build_chain()
        ctx = make_context()
        rows = [
            row("2023-04-01 08:00", "Alice", "Hello"),
            row("2023-04-01 08:01", "Bob", "사진"),
            row("2023-04-01 08:02", "Alice", "동영상"),
            row("2023-04-01 08:03", "Bob", "보이스톡"),
            row("2023-04-01 08:04", "Alice", "0:05"),  # duration, consumed
            row("2023-04-01 08:05", "Bob", "Goodbye"),
        ]
        for r in rows:
            chain.handle(r, ctx)

        self.assertEqual(ctx["totals"]["photos_sent"], 1)
        self.assertEqual(ctx["totals"]["videos_sent"], 1)
        self.assertEqual(ctx["totals"]["voice_calls"], 1)
        self.assertEqual(len(ctx["text_rows"]), 2)  # Hello, Goodbye

    def test_order_matters_photo_before_text(self) -> None:
        """PhotoHandler runs before TextMessageHandler, so '사진' is not text."""
        chain = build_chain()
        ctx = make_context()
        chain.handle(row("2023-04-01", "A", "사진"), ctx)
        self.assertEqual(ctx["totals"]["photos_sent"], 1)
        self.assertEqual(len(ctx["text_rows"]), 0)

    def test_summary_roundtrip(self) -> None:
        chain = build_chain()
        ctx = make_context()
        chain.handle(row("2023-04-01", "A", "사진"), ctx)
        chain.handle(row("2023-04-02", "B", "동영상"), ctx)

        summary = context_to_summary(ctx)
        self.assertEqual(summary["totals"]["photos_sent"], 1)
        self.assertEqual(summary["totals"]["videos_sent"], 1)
        self.assertIn("2023-04-01", summary["by_date"])
        self.assertIn("2023-04-02", summary["by_date"])

    def test_handles_empty_or_whitespace_message_safely(self) -> None:
        """Row with None/empty message should not crash."""
        chain = build_chain()
        ctx = make_context()
        chain.handle(["2023-04-01", "A", ""], ctx)
        chain.handle(["2023-04-01", "B", "  "], ctx)
        # Empty/whitespace goes to text
        self.assertEqual(len(ctx["text_rows"]), 2)


if __name__ == "__main__":
    unittest.main()
