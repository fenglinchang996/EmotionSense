"""Shared paths and JSONL helpers for long-text tasks."""

import json
from pathlib import Path

TASK_DIR = Path(__file__).resolve().parent
ROOT = TASK_DIR.parent.parent

SOURCE_PATH = (
    ROOT / "data" / "sources" / "dailydialog" / "long_text" / "annotations.jsonl"
)
ANNOTATIONS_DIR = TASK_DIR / "annotations"
FULL_PATH = ANNOTATIONS_DIR / "long-text.full.jsonl"

SPLITS_DIR = ANNOTATIONS_DIR / "splits"
SPLIT_NAMES = ("train", "dev", "test")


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
