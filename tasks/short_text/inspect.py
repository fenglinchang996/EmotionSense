"""Validate short-text annotations and taxonomy mapping.

Run from the project root: uv run python -m tasks.short_text.inspect
"""

import argparse
import json
from pathlib import Path

from taxonomy.encoding import check_mapping

from .merge import FULL_PATH, validate

ROOT = Path(__file__).resolve().parent.parent.parent
ANNOTATIONS = FULL_PATH
TAXONOMY = ROOT / "taxonomy" / "taxonomy-fine.jsonl"
FAMILY_MAPPING = ROOT / "taxonomy" / "mapping-fine-to-family-v1.json"
GO_MAPPING = ROOT / "taxonomy" / "mapping-fine-to-go-v1.json"
GO_TAXONOMY = ROOT / "taxonomy" / "taxonomy-go.jsonl"
TAXONOMY_VERSION = "fine"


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


def check_labels(rows: list[dict], taxonomy: list[dict], path: Path = ANNOTATIONS) -> None:
    """Check that every annotation uses valid taxonomy labels."""
    label_id_set = {item["id"] for item in taxonomy}
    for item in taxonomy:
        if "exclusive" in item and not isinstance(item["exclusive"], bool):
            raise ValueError(f"{TAXONOMY}: {item['id']}: exclusive must be a boolean")
    exclusive_ids = {item["id"] for item in taxonomy if item.get("exclusive", False)}
    for row_number, row in enumerate(rows, 1):
        labels = row["labels"]
        location = f"{path}:{row_number}"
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


def load_mapping(mapping_name: str, taxonomy: list[dict]) -> tuple[dict, dict[str, str]]:
    label_ids = [item["id"] for item in taxonomy]
    if not label_ids or len(label_ids) != len(set(label_ids)):
        raise ValueError("Taxonomy is empty or has duplicate label IDs")
    mapping_path = FAMILY_MAPPING if mapping_name == "family" else GO_MAPPING
    mapping = json.loads(mapping_path.read_text(encoding="utf-8"))
    source_to_target = check_mapping(
        mapping, label_ids, TAXONOMY_VERSION, mapping_name, "v1", mapping_path
    )
    if mapping_name == "go":
        go_ids = [item["id"] for item in read_jsonl(GO_TAXONOMY)]
        if mapping["target_labels"] != go_ids:
            raise ValueError(f"{mapping_path}: target_labels must match {GO_TAXONOMY}")
    return mapping, source_to_target


def main() -> None:
    parser = argparse.ArgumentParser(description="Validate short-text annotations and mapping.")
    parser.add_argument("--dataset", type=Path, default=ANNOTATIONS, help="Annotations JSONL to inspect (default: annotations/short-text.full.jsonl)")
    parser.add_argument("--mapping", choices=("family", "go"), default="family")
    args = parser.parse_args()

    rows = read_jsonl(args.dataset)
    taxonomy = read_jsonl(TAXONOMY)
    if not rows:
        raise ValueError(f"No annotations in {args.dataset}")
    load_mapping(args.mapping, taxonomy)
    for row_number, row in enumerate(rows, 1):
        source = row.get("source") if isinstance(row, dict) else None
        dataset = source.get("dataset") if isinstance(source, dict) else None
        validate(row, dataset, f"{args.dataset}:{row_number}")
    check_labels(rows, taxonomy, args.dataset)
    print(f"Validated {args.dataset} with {args.mapping} mapping")


if __name__ == "__main__":
    main()
