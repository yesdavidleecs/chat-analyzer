import csv
from collections import defaultdict
from pathlib import Path

csv_path = Path("sample/chats.csv")
out_dir = Path("sample/chunks")
out_dir.mkdir(parents=True, exist_ok=True)

# Group rows by year-month
chunks = defaultdict(list)
date_fmt = "%Y-%m-%d %H:%M:%S"

with open(csv_path, "r", encoding="utf-8") as f:
    reader = csv.reader(f)
    header = next(reader)

    for row in reader:
        date = row[0]
        year_month = date[:7]  # "YYYY-MM"
        chunks[year_month].append(row)

# Write one CSV per year-month
for year_month in sorted(chunks.keys()):
    out_path = out_dir / f"chats_{year_month}.csv"
    with open(out_path, "w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(header)
        writer.writerows(chunks[year_month])
    print(f"  {out_path.name}: {len(chunks[year_month]):,} rows")

print(f"\nWrote {len(chunks)} chunk(s) to {out_dir}/")
