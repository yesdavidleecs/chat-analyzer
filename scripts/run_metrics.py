#!/usr/bin/env python3
"""
Thin CLI: run classification metrics on chat chunk(s).
Usage: python -m scripts.run_metrics [--chunk path | --all-chunks] [--output-dir path] [--text-csv]
"""
import argparse
import json
import sys
from pathlib import Path

# Allow importing langextract_app when run from project root
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from langextract_app import io
from langextract_app.metrics import process_chat_csv, write_non_text_summary, write_text_only_csv


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Run classification metrics on chat chunk(s)"
    )
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument(
        "--chunk",
        type=Path,
        help="Single chunk CSV path",
    )
    group.add_argument(
        "--all-chunks",
        action="store_true",
        help="Process all chunks in default chunks dir",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=io.get_output_dir(),
        help="Output directory for summary and optional text CSV",
    )
    parser.add_argument(
        "--text-csv",
        action="store_true",
        help="Also write text-only CSV per chunk",
    )
    args = parser.parse_args()

    chunks: list[Path] = []
    if args.chunk:
        if not args.chunk.exists():
            print(f"Error: chunk not found: {args.chunk}", file=sys.stderr)
            sys.exit(1)
        chunks = [args.chunk]
    else:
        chunks_dir = io.get_chunks_dir()
        if not chunks_dir.exists():
            print(f"Error: chunks dir not found: {chunks_dir}", file=sys.stderr)
            sys.exit(1)
        chunks = sorted(chunks_dir.glob("chats_*.csv"))

    if not chunks:
        print("No chunks to process", file=sys.stderr)
        sys.exit(0)

    args.output_dir.mkdir(parents=True, exist_ok=True)

    for path in chunks:
        ctx = process_chat_csv(path)
        stem = path.stem  # e.g. chats_2023-04
        summary_path = args.output_dir / f"{stem}_summary.json"
        write_non_text_summary(ctx, summary_path)
        print(f"  {path.name}: {len(ctx['text_rows']):,} text, summary -> {summary_path.name}")
        if args.text_csv:
            text_path = args.output_dir / f"{stem}_text.csv"
            write_text_only_csv(ctx, text_path)
            print(f"    text CSV -> {text_path.name}")

    print(f"\nProcessed {len(chunks)} chunk(s) to {args.output_dir}/")


if __name__ == "__main__":
    main()
