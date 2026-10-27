"""Create stable, provisional train/dev/test splits for short texts.

Run from the project root: uv run python -m tasks.short_text.split
"""

import hashlib
import json
from collections import Counter

from taxonomy.encoding import check_mapping, map_labels

from .merge import validate
from .inspect import (
    ANNOTATIONS,
    FAMILY_MAPPING,
    TAXONOMY,
    TAXONOMY_VERSION,
    check_labels,
    read_jsonl,
)
SPLIT_NAMES = ("train", "dev", "test")
SPLITS_DIR = ANNOTATIONS.parent / "splits"


def split_for_source(source: dict) -> str:
    """Assign the same source record to the same split across runs."""
    key = json.dumps(
        [source["dataset"], source["record_id"]],
        ensure_ascii=False,
        separators=(",", ":"),
    ).encode("utf-8")
    bucket = int.from_bytes(hashlib.sha256(key).digest(), "big") % 10
    if bucket < 8:
        return "train"
    if bucket == 8:
        return "dev"
    return "test"


def make_splits(rows: list[dict]) -> dict[str, list[dict]]:
    splits = {name: [] for name in SPLIT_NAMES}
    seen = set()
    seen_text = set()
    for row in rows:
        source = row["source"]
        key = (source["dataset"], source["record_id"])
        if key in seen:
            raise ValueError(f"Duplicate source record: {key}")
        if row["text"] in seen_text:
            raise ValueError(f"Duplicate text across source records: {row['text'][:80]}")
        seen.add(key)
        seen_text.add(row["text"])
        splits[split_for_source(source)].append(row)
    return splits


def write_splits(splits: dict[str, list[dict]]) -> None:
    SPLITS_DIR.mkdir(parents=True, exist_ok=True)
    for name in SPLIT_NAMES:
        path = SPLITS_DIR / f"short-text.{name}.jsonl"
        content = "".join(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n" for row in splits[name])
        if not path.exists() or path.read_text(encoding="utf-8") != content:
            path.write_text(content, encoding="utf-8")
    print(f"Wrote train/dev/test splits to {SPLITS_DIR}")


def main() -> None:
    rows = read_jsonl(ANNOTATIONS)
    for row_number, row in enumerate(rows, 1):
        source = row.get("source") if isinstance(row, dict) else None
        dataset = source.get("dataset") if isinstance(source, dict) else None
        validate(row, dataset, f"{ANNOTATIONS}:{row_number}")
    taxonomy = read_jsonl(TAXONOMY)
    mapping = json.loads(FAMILY_MAPPING.read_text(encoding="utf-8"))
    label_ids = [item["id"] for item in taxonomy]
    if not rows or not label_ids or len(label_ids) != len(set(label_ids)):
        raise ValueError("Annotations or taxonomy are empty, or taxonomy IDs are duplicated")
    source_to_target = check_mapping(
        mapping, label_ids, TAXONOMY_VERSION, "family", "v1", FAMILY_MAPPING
    )
    check_labels(rows, taxonomy, ANNOTATIONS)
    splits = make_splits(rows)
    if any(not splits[name] for name in SPLIT_NAMES):
        raise ValueError("Each train/dev/test split must contain at least one record")
    print(f"Rows: {len(rows)}; mapping: {FAMILY_MAPPING.name}")
    print("Rows per split:", {name: len(splits[name]) for name in SPLIT_NAMES})

    datasets = sorted({row["source"]["dataset"] for row in rows})
    print("Rows per dataset (train / dev / test):")
    for dataset in datasets:
        counts = [
            sum(row["source"]["dataset"] == dataset for row in splits[name])
            for name in SPLIT_NAMES
        ]
        print(f"  {dataset}: {' / '.join(map(str, counts))}")

    counts_by_split = {
        name: Counter(
            target
            for row in splits[name]
            for target in map_labels(row["labels"], source_to_target)
        )
        for name in SPLIT_NAMES
    }
    print("Rows per output class (train / dev / test):")
    for target in mapping["target_labels"]:
        counts = [counts_by_split[name][target] for name in SPLIT_NAMES]
        missing = "  <- missing in at least one split" if 0 in counts else ""
        print(f"  {target}: {' / '.join(map(str, counts))}{missing}")
    write_splits(splits)


if __name__ == "__main__":
    main()
