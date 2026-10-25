"""Inspect short-text annotations before building a training dataset.

Run from the project root: uv run python -m data.inspect
"""

import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ANNOTATIONS = ROOT / "data" / "annotations" / "short-text.jsonl"
TAXONOMY = ROOT / "taxonomy" / "taxonomy-v1.jsonl"
MAPPING = ROOT / "taxonomy" / "taxonomy-v1-mapping-v1.json"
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


def check_mapping(mapping: dict, label_ids: list[str]) -> None:
    """Check mapping coverage and the fixed order of model outputs."""
    location = str(MAPPING)
    if mapping.get("taxonomy_version") != TAXONOMY_VERSION:
        raise ValueError(f"{location}: taxonomy_version must be {TAXONOMY_VERSION}")
    if not isinstance(mapping.get("mapping_id"), str) or not mapping["mapping_id"]:
        raise ValueError(f"{location}: mapping_id must be a nonempty string")
    target_ids = mapping.get("target_labels")
    if (
        not isinstance(target_ids, list)
        or not target_ids
        or any(not isinstance(item, str) or not item for item in target_ids)
        or len(target_ids) != len(set(target_ids))
    ):
        raise ValueError(f"{location}: target_labels must be a nonempty list of unique strings")
    source_to_target = mapping.get("source_to_target")
    if not isinstance(source_to_target, dict):
        raise TypeError(f"{location}: source_to_target must be an object")
    source_ids = set(label_ids)
    if set(source_to_target) != source_ids:
        raise ValueError(
            f"{location}: missing source labels {sorted(source_ids - set(source_to_target))}; "
            f"extra source labels {sorted(set(source_to_target) - source_ids)}"
        )
    if any(not isinstance(target, str) for target in source_to_target.values()):
        raise ValueError(f"{location}: output class IDs must be strings")
    invalid_targets = set(source_to_target.values()) - set(target_ids)
    if invalid_targets:
        raise ValueError(f"{location}: undefined output classes {sorted(invalid_targets)}")
    unused_targets = set(target_ids) - set(source_to_target.values())
    if unused_targets:
        raise ValueError(f"{location}: output classes without source labels {sorted(unused_targets)}")


def encode_targets(rows: list[dict], mapping: dict) -> list[list[int]]:
    """Map source labels to model outputs and build multi-hot target rows."""
    target_ids = mapping["target_labels"]
    source_to_target = mapping["source_to_target"]
    target_index = {label: index for index, label in enumerate(target_ids)}
    targets = []
    for row in rows:
        target = [0] * len(target_ids)
        for label in row["labels"]:
            target[target_index[source_to_target[label]]] = 1
        targets.append(target)
    return targets


def main() -> None:
    rows = read_jsonl(ANNOTATIONS)
    taxonomy = read_jsonl(TAXONOMY)
    mapping = json.loads(MAPPING.read_text(encoding="utf-8"))
    label_ids = [item["id"] for item in taxonomy]
    if not rows or not label_ids or len(label_ids) != len(set(label_ids)):
        raise ValueError("Annotations or taxonomy are empty, or taxonomy IDs are duplicated")
    check_mapping(mapping, label_ids)
    check_labels(rows, taxonomy)

    print(
        f"Rows: {len(rows)}; taxonomy labels: {len(label_ids)}; "
        f"output classes: {len(mapping['target_labels'])}"
    )
    print("Mapping ID:", mapping["mapping_id"])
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

    targets = encode_targets(rows, mapping)
    print("Target matrix shape:", len(targets), len(targets[0]))


if __name__ == "__main__":
    main()
