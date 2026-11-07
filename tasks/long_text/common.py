"""Shared paths and JSONL helpers for long-text tasks."""

import json
import tomllib
from pathlib import Path
from typing import Any

from taxonomy.encoding import check_mapping

TASK_DIR = Path(__file__).resolve().parent
CONFIG_PATH = TASK_DIR / "config.toml"
ROOT = TASK_DIR.parent.parent
ARTIFACTS_DIR = ROOT / "artifacts"

SOURCE_PATH = (
    ROOT / "data" / "sources" / "dailydialog" / "long_text" / "annotations.jsonl"
)
ANNOTATIONS_DIR = TASK_DIR / "annotations"
FULL_PATH = ANNOTATIONS_DIR / "long-text.full.jsonl"

SPLITS_DIR = ANNOTATIONS_DIR / "splits"
SPLIT_NAMES = ("train", "dev", "test")

TAXONOMY_VERSION = "fine"
TAXONOMY_PATH = ROOT / "taxonomy" / f"taxonomy-{TAXONOMY_VERSION}.jsonl"


def read_jsonl(path: Path) -> list[dict]:
    """Read one complete record from each line"""
    rows = []

    with path.open(encoding="utf-8") as stream:
        for line in stream:
            row = json.loads(line)
            rows.append(row)

    return rows


def write_jsonl(path: Path, rows: list[dict]) -> None:
    """Write records, leaving an identical existing file untouched."""
    lines = []

    for row in rows:
        line = json.dumps(row, ensure_ascii=False, separators=(",", ":"))
        lines.append(line)

    content = "\n".join(lines) + ("\n" if lines else "")

    if path.exists() and path.read_text(encoding="utf-8") == content:
        return

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def load_config(path: Path = CONFIG_PATH) -> dict:
    content = path.read_text(encoding="utf-8")
    return tomllib.loads(content)


def get_checkpoint_path(config: dict) -> Path:
    mapping_name = config["taxonomy"]["mapping"].replace("-", "_")
    suffix = "_weighted" if config["train"]["use_pos_weight"] else ""
    return ARTIFACTS_DIR / f"long_text_{mapping_name}{suffix}.pt"


def load_mapping(name: str, version: str) -> tuple[dict, dict[str, str]]:
    taxonomy = read_jsonl(TAXONOMY_PATH)
    label_ids: list[str] = [item["id"] for item in taxonomy]

    mapping_path = (
        ROOT / "taxonomy" / f"mapping-{TAXONOMY_VERSION}-to-{name}-{version}.json"
    )
    mapping: dict[str, Any] = json.loads(mapping_path.read_text(encoding="utf-8"))
    source_to_target = check_mapping(
        mapping, label_ids, TAXONOMY_VERSION, name, version, mapping_path
    )

    return mapping, source_to_target
