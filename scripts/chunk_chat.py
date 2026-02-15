#!/usr/bin/env python3
"""
Thin CLI: chunk chat CSV by year-month.
Usage: python -m scripts.chunk_chat [--input path] [--out-dir path]
"""
import argparse
import sys
from pathlib import Path

# Allow importing langextract_app when run from project root
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from langextract_app import io
from langextract_app.chunking import chunk_by_year_month


def main() -> None:
    parser = argparse.ArgumentParser(description="Chunk chat CSV by year-month")
    parser.add_argument(
        "--input",
        type=Path,
        default=io.get_input_dir() / "chats.csv",
        help="Input chat CSV path",
    )
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=io.get_chunks_dir(),
        help="Output directory for chunk CSVs",
    )
    args = parser.parse_args()

    if not args.input.exists():
        print(f"Error: input file not found: {args.input}", file=sys.stderr)
        sys.exit(1)

    written = chunk_by_year_month(args.input, args.out_dir)
    print(f"Wrote {len(written)} chunk(s) to {args.out_dir}/")
    for p in written:
        print(f"  {p.name}")


if __name__ == "__main__":
    main()
