"""Shared paths, taxonomy mapping loaders, and configuration for short_text tasks."""

import json
from pathlib import Path

from taxonomy.encoding import check_mapping

ROOT = Path(__file__).resolve().parent.parent.parent
DATA_SOURCES_DIR = ROOT / "data" / "sources"

TAXONOMY_PATH = ROOT / "taxonomy" / "taxonomy-fine.jsonl"
TAXONOMY_VERSION = "fine"

ANNOTATIONS_DIR = Path(__file__).resolve().parent / "annotations"
FULL_PATH = ANNOTATIONS_DIR / "short-text.full.jsonl"
SPLITS_DIR = ANNOTATIONS_DIR / "splits"
SPLIT_NAMES = ("train", "dev", "test")
SPLIT_PATHS = {name: SPLITS_DIR / f"short-text.{name}.jsonl" for name in SPLIT_NAMES}
ARTIFACTS_DIR = ROOT / "artifacts"

FAMILY_MAPPING = ROOT / "taxonomy" / "mapping-fine-to-family-v1.json"
GO_MAPPING = ROOT / "taxonomy" / "mapping-fine-to-go-v1.json"
GO_COMPACT_MAPPING = ROOT / "taxonomy" / "mapping-fine-to-go-compact-v1.json"
MAPPING_NAMES = ("family", "go", "go-compact")
GO_TAXONOMY = ROOT / "taxonomy" / "taxonomy-go.jsonl"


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


def get_mapping_info(mapping_name: str) -> tuple[Path, str]:
    if mapping_name == "family":
        return FAMILY_MAPPING, "family"
    if mapping_name == "go":
        return GO_MAPPING, "go"
    if mapping_name == "go-compact":
        return GO_COMPACT_MAPPING, "go-compact"
    raise ValueError(f"Unsupported mapping: {mapping_name}")


def load_mapping(
    mapping_name: str, taxonomy: list[dict]
) -> tuple[dict, dict[str, str]]:
    label_ids = [item["id"] for item in taxonomy]
    mapping_path, target_scheme = get_mapping_info(mapping_name)
    mapping = json.loads(mapping_path.read_text(encoding="utf-8"))
    source_to_target = check_mapping(
        mapping, label_ids, TAXONOMY_VERSION, target_scheme, "v1", mapping_path
    )
    if mapping_name == "go":
        go_ids = [item["id"] for item in read_jsonl(GO_TAXONOMY)]
        if mapping["target_labels"] != go_ids:
            raise ValueError(f"{mapping_path}: target_labels must match {GO_TAXONOMY}")
    return mapping, source_to_target
