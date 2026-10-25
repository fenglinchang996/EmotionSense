"""Create stable, provisional train/dev/test splits for short texts.

Run from the project root: uv run python -m data.split
"""

import hashlib
import json
from collections import Counter

from taxonomy.encoding import check_mapping, map_labels

from .inspect import (
    ANNOTATIONS,
    MAPPING,
    TAXONOMY,
    TAXONOMY_VERSION,
    check_labels,
    read_jsonl,
)

SPLIT_NAMES = ("train", "dev", "test")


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
    for row in rows:
        source = row["source"]
        key = (source["dataset"], source["record_id"])
        if key in seen:
            raise ValueError(f"Duplicate source record: {key}")
        seen.add(key)
        splits[split_for_source(source)].append(row)
    return splits


def main() -> None:
    rows = read_jsonl(ANNOTATIONS)
    taxonomy = read_jsonl(TAXONOMY)
    mapping = json.loads(MAPPING.read_text(encoding="utf-8"))
    label_ids = [item["id"] for item in taxonomy]
    if not rows or not label_ids or len(label_ids) != len(set(label_ids)):
        raise ValueError("Annotations or taxonomy are empty, or taxonomy IDs are duplicated")
    source_to_target = check_mapping(mapping, label_ids, TAXONOMY_VERSION, MAPPING)
    check_labels(rows, taxonomy)
    splits = make_splits(rows)
    print(f"Rows: {len(rows)}; mapping: {mapping['mapping_id']}")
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
            for target in map_labels(
                row["labels"], source_to_target, mapping["target_labels"]
            )
        )
        for name in SPLIT_NAMES
    }
    print("Rows per output class (train / dev / test):")
    for target in mapping["target_labels"]:
        counts = [counts_by_split[name][target] for name in SPLIT_NAMES]
        missing = "  <- missing in at least one split" if 0 in counts else ""
        print(f"  {target}: {' / '.join(map(str, counts))}{missing}")


if __name__ == "__main__":
    main()
