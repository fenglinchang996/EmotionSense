"""Prepare GoEmotions short texts.

Outputs deduplicated texts preserving source splits (train -> dev -> test) to:
    data/sources/goemotions/short_text/prepared.jsonl
"""

import argparse
import json
from pathlib import Path

from ..reader import load_splits

TASK_DIR = Path(__file__).resolve().parent
OUTPUT = TASK_DIR / "prepared.jsonl"
SPLIT_ORDER = ("train", "dev", "test")


def prepare_texts(output: Path = OUTPUT) -> list[dict]:
    _, splits = load_splits(*SPLIT_ORDER)

    seen_text = set()
    seen_ids = set()
    rows = []
    dropped_duplicates = {name: 0 for name in SPLIT_ORDER}

    for split in SPLIT_ORDER:
        for item in splits[split]:
            text = item["text"]
            comment_id = item["id"]
            if text in seen_text:
                dropped_duplicates[split] += 1
                continue
            if comment_id in seen_ids:
                raise ValueError(f"Duplicate comment ID across splits: {comment_id}")
            seen_text.add(text)
            seen_ids.add(comment_id)
            rows.append({
                "text": text,
                "source": {
                    "dataset": "goemotions",
                    "record_id": comment_id,
                },
                "source_split": split,
            })

    output.parent.mkdir(parents=True, exist_ok=True)
    content = "".join(
        json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n"
        for row in rows
    )
    if not output.exists() or output.read_text(encoding="utf-8") != content:
        output.write_text(content, encoding="utf-8")

    split_counts = {
        name: sum(1 for r in rows if r["source_split"] == name)
        for name in SPLIT_ORDER
    }
    print(f"Prepared {len(rows)} records in {output}")
    print(f"  Retained: {split_counts}")
    print(f"  Duplicates dropped: {dropped_duplicates}")
    return rows


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output",
        type=Path,
        default=OUTPUT,
        help="Target output path for prepared.jsonl",
    )
    args = parser.parse_args(argv)
    prepare_texts(args.output)


if __name__ == "__main__":
    main()
