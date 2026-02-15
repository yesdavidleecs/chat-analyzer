"""
Extraction: load chat CSV as transcript, run LangExtract.
Uses io for CSV read. No dependency on chunking/metrics.
"""
from pathlib import Path
from typing import Any

from . import io


def load_transcript_from_csv(
    path: Path | str,
    *,
    encoding: str = io.DEFAULT_ENCODING,
) -> str:
    """
    Load a chat CSV and format as transcript: "User: Message" lines.

    CSV rows are [date, user, message]. Output format matches LangExtract examples.
    """
    path = Path(path)
    _, rows = io.read_chat_csv(path, encoding=encoding)
    lines = []
    for row in rows:
        user = (row[1] or "").strip()
        message = (row[2] or "").strip()
        lines.append(f"{user}: {message}")
    return "\n".join(lines)


def run_extraction(
    transcript: str,
    prompt_description: str,
    examples: list[Any],
    model_id: str = "gemini-2.5-flash",
    **kwargs: Any,
) -> Any:
    """
    Run LangExtract on the transcript. Returns the lx.extract(...) result.
    """
    from dotenv import load_dotenv

    load_dotenv(io.get_project_root() / ".env")
    import langextract as lx

    return lx.extract(
        text_or_documents=transcript,
        prompt_description=prompt_description,
        examples=examples,
        model_id=model_id,
        **kwargs,
    )
