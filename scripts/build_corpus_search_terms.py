#!/usr/bin/env python3
"""Write the search list for the corpus books (review scraping).

Reads the corpus book list (books.csv) and the batch1 snapshot list from the
LARP corpus data folder and writes data/search_terms/corpus_search_terms.csv.
Corpus titles are Miquan titles, so each title is used as the search query.
Books in the snapshot (text available) come first, so a partial run covers them.

python3 scripts/build_corpus_search_terms.py --larp-data ~/LARP_corpus_data
"""

from __future__ import annotations

import argparse
import csv
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent.parent
DEFAULT_OUTPUT = PROJECT_DIR / "data" / "search_terms" / "corpus_search_terms.csv"


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--larp-data", type=Path, default=Path.home() / "LARP_corpus_data")
    parser.add_argument("--snapshot", default="batch1")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()

    books = read_csv(args.larp_data / "books.csv")
    snapshot = read_csv(args.larp_data / "snapshot" / args.snapshot / "books.csv")
    included = {row["folder"] for row in snapshot if row["included"] == "yes"}

    rows = [
        {
            "query": book["title"].strip(),
            "corpus_idx": book["idx"],
            "in_snapshot": "yes" if book["folder"] in included else "no",
        }
        for book in books
    ]
    if len({row["query"] for row in rows}) != len(rows):
        raise SystemExit("books.csv has duplicate titles; queries must be unique.")
    rows.sort(key=lambda row: (row["in_snapshot"] != "yes", int(row["corpus_idx"])))

    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=["query", "corpus_idx", "in_snapshot"])
        writer.writeheader()
        writer.writerows(rows)
    n_in = sum(row["in_snapshot"] == "yes" for row in rows)
    print(f"Wrote {len(rows)} queries ({n_in} in snapshot {args.snapshot}) to {args.output}")


if __name__ == "__main__":
    main()
