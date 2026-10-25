"""Inspect short-text annotations before building a training dataset.

Run from the project root: uv run python -m data.inspect
"""

import argparse
import json
from collections import Counter
from pathlib import Path

from taxonomy.encoding import check_mapping, map_labels, multi_hot

ROOT = Path(__file__).resolve().parent.parent
ANNOTATIONS = ROOT / "data" / "annotations" / "short-text.jsonl"
TAXONOMY = ROOT / "taxonomy" / "taxonomy-v1.jsonl"
MAPPING = ROOT / "taxonomy" / "taxonomy-v1-mapping-v1.json"
GO_MAPPING = ROOT / "taxonomy" / "taxonomy-v1-mapping-go.json"
GO_TAXONOMY = ROOT / "taxonomy" / "taxonomy-go.jsonl"
TAXONOMY_VERSION = "v1"


def read_jsonl(path: Path) -> list[dict]:
    """Read JSON Lines; include the file and line number in parse errors."""
    rows = []
    with path.open(encoding="utf-8") as stream:
        for line_number, line in enumerate(stream, 1):
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError as error:
                raise ValueError(f"{path}:{line_number}: {error.msg}") from error
    return rows


def check_labels(rows: list[dict], taxonomy: list[dict]) -> None:
    """Check that every annotation uses valid taxonomy labels."""
    label_id_set = {item["id"] for item in taxonomy}
    for item in taxonomy:
        if "exclusive" in item and not isinstance(item["exclusive"], bool):
            raise ValueError(f"{TAXONOMY}: {item['id']}: exclusive must be a boolean")
    exclusive_ids = {item["id"] for item in taxonomy if item.get("exclusive", False)}
    for row_number, row in enumerate(rows, 1):
        labels = row["labels"]
        location = f"{ANNOTATIONS}:{row_number}"
        if not isinstance(labels, list) or not labels:
            raise ValueError(f"{location}: labels must be a nonempty list")
        if any(not isinstance(label, str) for label in labels):
            raise ValueError(f"{location}: label IDs must be strings")
        label_set = set(labels)
        if len(labels) != len(label_set):
            raise ValueError(f"{location}: duplicate labels")
        if not label_set.issubset(label_id_set):
            raise ValueError(
                f"{location}: unknown labels {sorted(label_set - label_id_set)}"
            )
        if len(labels) > 1 and label_set & exclusive_ids:
            raise ValueError(
                f"{location}: exclusive labels cannot be combined with others: "
                f"{sorted(label_set & exclusive_ids)}"
            )
        if row["taxonomy_version"] != TAXONOMY_VERSION:
            raise ValueError(f"{location}: taxonomy_version must be {TAXONOMY_VERSION}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Inspect V1 annotations with a selected mapping.")
    parser.add_argument("--mapping", choices=("v1", "go"), default="v1")
    args = parser.parse_args()
    mapping_path = MAPPING if args.mapping == "v1" else GO_MAPPING

    rows = read_jsonl(ANNOTATIONS)
    taxonomy = read_jsonl(TAXONOMY)
    mapping = json.loads(mapping_path.read_text(encoding="utf-8"))
    label_ids = [item["id"] for item in taxonomy]
    if not rows or not label_ids or len(label_ids) != len(set(label_ids)):
        raise ValueError("Annotations or taxonomy are empty, or taxonomy IDs are duplicated")
    source_to_target = check_mapping(mapping, label_ids, TAXONOMY_VERSION, mapping_path)
    check_labels(rows, taxonomy)
    if args.mapping == "go":
        if mapping.get("target_taxonomy_version") != "go":
            raise ValueError(f"{mapping_path}: target_taxonomy_version must be go")
        go_ids = [item["id"] for item in read_jsonl(GO_TAXONOMY)]
        if mapping["target_labels"] != go_ids:
            raise ValueError(f"{mapping_path}: target_labels must match {GO_TAXONOMY}")
    mappable_rows = [
        row for row in rows if set(row["labels"]).issubset(source_to_target)
    ]
    excluded_rows = len(rows) - len(mappable_rows)

    print(
        f"Rows: {len(rows)}; taxonomy labels: {len(label_ids)}; "
        f"output classes: {len(mapping['target_labels'])}"
    )
    print("Mapping ID:", mapping["mapping_id"])
    print("Mappable rows:", len(mappable_rows), "Excluded rows:", excluded_rows)
    print("Verification status:", dict(Counter(row["verified"] for row in rows)))
    print(
        "Labels per row:",
        dict(sorted(Counter(len(row["labels"]) for row in rows).items())),
    )
    print(
        "Datasets:",
        dict(Counter(row["source"]["dataset"] for row in rows)),
    )
    print("Rows per source label:")
    for label, count in Counter(
        label for row in rows for label in row["labels"]
    ).most_common():
        print(f"  {label}: {count}")

    targets = [
        multi_hot(
            map_labels(row["labels"], source_to_target, mapping["target_labels"]),
            mapping["target_labels"],
        )
        for row in mappable_rows
    ]
    print("Target matrix shape:", len(targets), len(mapping["target_labels"]))


if __name__ == "__main__":
    main()
