"""Create short-text train/dev/test files, preserving source splits when present.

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


def source_hash(source: dict) -> int:
    key = json.dumps(
        [source["dataset"], source["record_id"]],
        ensure_ascii=False,
        separators=(",", ":"),
    ).encode("utf-8")
    return int.from_bytes(hashlib.sha256(key).digest(), "big")


def split_for_source(source: dict) -> str:
    """Assign records without a source split to the same split across runs."""
    bucket = source_hash(source) % 10
    if bucket < 8:
        return "train"
    if bucket == 8:
        return "dev"
    return "test"


def make_splits(rows: list[dict]) -> dict[str, list[dict]]:
    splits = {name: [] for name in SPLIT_NAMES}
    seen = set()
    seen_text = set()
    source_parts = {}
    train_rows = {}
    for row in rows:
        source = row["source"]
        dataset = source["dataset"]
        key = (dataset, source["record_id"])
        if key in seen:
            raise ValueError(f"Duplicate source record: {key}")
        if row["text"] in seen_text:
            raise ValueError(f"Duplicate text across source records: {row['text'][:80]}")
        seen.add(key)
        seen_text.add(row["text"])
        source_parts.setdefault(dataset, set()).add(row.get("source_split"))
        if row.get("source_split") == "train":
            train_rows.setdefault(dataset, []).append(row)

    dev_ids = {}
    for dataset, parts in source_parts.items():
        if None in parts and len(parts) > 1:
            raise ValueError(f"{dataset}: source_split must be present for every record when used")
        if parts == {"train", "test"}:
            candidates = train_rows[dataset]
            count = max(1, len(candidates) // 10) if len(candidates) > 1 else 0
            dev_ids[dataset] = {
                row["source"]["record_id"]
                for row in sorted(candidates, key=lambda row: source_hash(row["source"]))[:count]
            }

    for row in rows:
        source = row["source"]
        dataset = source["dataset"]
        source_split = row.get("source_split")
        if source_split == "train" and source["record_id"] in dev_ids.get(dataset, ()):
            split = "dev"
        else:
            split = source_split or split_for_source(source)
        splits[split].append(row)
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
    print("Final split (rows and share of total):")
    for name in SPLIT_NAMES:
        count = len(splits[name])
        print(f"  {name}: {count} ({count / len(rows):.1%})")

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
