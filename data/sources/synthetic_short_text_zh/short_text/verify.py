"""Read-only report of synthetic short-text decisions and seed-label agreement.

Checks:
1. Annotation schema and taxonomy label validity (including exclusive rules).
2. Exact 1-to-1 alignment of record_id and text between raw/prepared and annotations.
3. Blind re-annotation hit rate (whether seed_label is present in annotated labels).
4. Character length and label distributions.

Run from the project root:
    uv run python -m data.sources.synthetic_short_text_zh.short_text.verify
"""

import argparse
import json
from collections import Counter
from pathlib import Path

from data.short_text.annotation_inspect import (
    TAXONOMY_PATH as TAXONOMY,
)
from data.short_text.annotation_inspect import (
    decision_path,
    load_current_annotations,
    read_jsonl,
)

TASK_DIR = Path(__file__).resolve().parent
SOURCE_DIR = TASK_DIR.parent
BATCHES_DIR = SOURCE_DIR / "raw" / "batches"
PREPARED_PATH = TASK_DIR / "prepared.jsonl"
DATASET_NAME = "synthetic_short_text_zh"
DEFAULT_ANNOTATION_PATH = decision_path(DATASET_NAME)


def load_raw_map() -> dict[str, dict]:
    raw_map = {}
    for path in sorted(BATCHES_DIR.glob("batch_*.jsonl")):
        for line_no, line in enumerate(
            path.read_text(encoding="utf-8").splitlines(), 1
        ):
            if not line.strip():
                continue
            entry = json.loads(line)
            rid = entry["record_id"]
            if rid in raw_map:
                raise ValueError(f"{path}:{line_no}: duplicate record_id {rid}")
            raw_map[rid] = entry
    return raw_map


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--annotations",
        type=Path,
        default=DEFAULT_ANNOTATION_PATH,
        help="Path to annotations JSONL file",
    )
    args = parser.parse_args()

    raw_map = load_raw_map()
    if not raw_map:
        raise FileNotFoundError(f"No raw batch records found under {BATCHES_DIR}")
    ann_rows, report = load_current_annotations(DATASET_NAME, PREPARED_PATH, args.annotations)
    taxonomy = read_jsonl(TAXONOMY)
    for row in ann_rows:
        rid = row["source"]["record_id"]
        if rid not in raw_map:
            raise ValueError(f"{args.annotations}: record_id {rid} not found in raw batches")
        if row["text"] != raw_map[rid]["text"].strip():
            raise ValueError(f"{args.annotations}: text mismatch with raw batch for {rid}")

    print(f"Aligned annotations: {len(ann_rows)}/{report['prepared_count']}; missing: {len(report['missing_ids'])}; changed text: {len(report['changed_ids'])}")
    if not ann_rows:
        print("No aligned annotations for a seed-label report.")
        return

    # Compare blind annotations with seed_label
    hits = 0
    misses = []
    label_counter = Counter()
    seed_counter = Counter()
    lengths = []

    for row in ann_rows:
        rid = row["source"]["record_id"]
        raw_entry = raw_map[rid]
        seed = raw_entry["seed_label"]
        seed_counter[seed] += 1
        labels = row["labels"]
        for lb in labels:
            label_counter[lb] += 1
        lengths.append(len(row["text"]))

        if seed in labels:
            hits += 1
        else:
            misses.append((rid, seed, labels, row["text"]))

    total = len(ann_rows)
    print(f"Checked {total} annotated records against {len(raw_map)} raw records.")
    print(f"Seed label hit rate: {hits}/{total} ({hits / total:.1%})")
    print(
        f"Text length (chars): min={min(lengths)}, median={sorted(lengths)[total // 2]}, max={max(lengths)}"
    )
    print(f"Distinct fine labels present: {len(label_counter)} / {len(taxonomy)}")
    fine_counts = [label_counter[item["id"]] for item in taxonomy]
    print(
        f"Fine label frequency (across 58 classes): min={min(fine_counts)}, median={sorted(fine_counts)[len(fine_counts) // 2]}, max={max(fine_counts)}"
    )
    print("Top 10 fine labels:", dict(label_counter.most_common(10)))
    print("Bottom 10 fine labels:", dict(label_counter.most_common()[-10:]))

    if misses:
        print(f"\nRecords where seed_label was not in blind labels ({len(misses)}):")
        for rid, seed, labels, text in misses[:20]:
            print(f"  - {rid}: seed={seed} | blind={labels} | text={text}")


if __name__ == "__main__":
    main()
