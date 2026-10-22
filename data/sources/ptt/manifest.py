"""Persistent page and article progress for the PTT crawler."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from data.common.http import CrawlError
from data.sources.ptt.structure import write_record


def fetched_at() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def load(path: Path) -> dict:
    if not path.exists():
        return {"schema_version": 1, "boards": {}}
    try:
        manifest = json.loads(path.read_text(encoding="utf-8"))
        if manifest["schema_version"] != 1 or not isinstance(manifest["boards"], dict):
            raise ValueError("unsupported manifest structure")
        return manifest
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise CrawlError(f"Invalid PTT crawl manifest at {path}: {exc}") from exc


def save(path: Path, manifest: dict) -> None:
    write_record(path, manifest)


def older_page(board: dict) -> int | None:
    pages = board["pages"]
    if not pages:
        return None
    known = {int(number) for number in pages}
    for number in range(max(known), min(known) - 1, -1):
        if number not in known or pages[str(number)]["status"] == "partial":
            return number
    return min(known) - 1 or None


def newer_page(board: dict) -> int:
    pages = board["pages"]
    if not pages:
        raise CrawlError("Board has no numbered page in crawl manifest")
    return max(map(int, pages))
