# langextract

Chat CSV pipeline: chunk by month → classify & summarize → (optional) run LangExtract.

**Requires:** Python 3.10+, CSV with columns like `Date`, `User`, `Message` (KakaoTalk-style).

## Setup

```bash
python -m venv venv
source venv/bin/activate   # or: venv\Scripts\activate on Windows
pip install -r requirements.txt
```

Put your main chat export at `data/input/chats.csv`. Add `.env` with `GOOGLE_API_KEY` if you use extraction.

## Usage

**1. Chunk by year-month** (one CSV per month)

```bash
python -m scripts.chunk_chat
# → writes data/chunks/chats_2023-04.csv, chats_2023-05.csv, ...
```

Custom paths:

```bash
python -m scripts.chunk_chat --input path/to/chats.csv --out-dir path/to/chunks
```

**2. Run metrics** (counts: photos, videos, calls, text per day)

Single chunk:

```bash
python -m scripts.run_metrics --chunk data/chunks/chats_2023-04.csv
```

All chunks:

```bash
python -m scripts.run_metrics --all-chunks
```

With text-only CSVs (for later extraction):

```bash
python -m scripts.run_metrics --all-chunks --text-csv
```

Outputs go to `data/output/`: `chats_YYYY-MM_summary.json` (and optionally `chats_YYYY-MM_text.csv`).

## Summary format

Each `*_summary.json` has:

- **by_date** – counts per day: `photos_sent`, `videos_sent`, `video_calls`, `voice_calls`, `text_messages`, `all_messages`
- **totals** – same keys, summed over the period

## In code

```python
from langextract_app.chunking import chunk_by_year_month
from langextract_app.metrics import process_chat_csv, write_non_text_summary
from langextract_app.classification import build_chain, make_context

# Chunk
chunk_by_year_month("data/input/chats.csv", "data/chunks")

# Metrics
ctx = process_chat_csv("data/chunks/chats_2023-04.csv")
write_non_text_summary(ctx, "data/output/summary.json")
```

Run tests: `python -m unittest discover -s tests -v`
