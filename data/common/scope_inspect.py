"""Summarize an independent scope file or inspect one Id with its prepared text."""

import argparse
import json
import re
from collections import Counter
from pathlib import Path

from .scope_decisions import validate_model_scope

SOURCES = Path(__file__).resolve().parent.parent / "sources"
FIELDS = ("formats", "genres", "topics")


def read_scope(path: Path) -> dict[str, dict]:
    rows = {}
    with path.open(encoding="utf-8") as stream:
        for number, line in enumerate(stream, 1):
            entry = json.loads(line)
            location = f"{path}:{number}"
            if not isinstance(entry, dict) or not isinstance(entry.get("record_id"), str):
                raise ValueError(f"{location}: missing record_id")
            record_id = entry["record_id"]
            if not record_id or record_id in rows:
                raise ValueError(f"{location}: empty or duplicate record_id")
            rows[record_id] = validate_model_scope(entry.get("scope"), location)
    if not rows:
        raise ValueError(f"{path}: empty scope file")
    return rows


def find_text(path: Path, record_id: str, dataset: str) -> dict:
    with path.open(encoding="utf-8") as stream:
        for number, line in enumerate(stream, 1):
            row = json.loads(line)
            source = row.get("source", {})
            if source.get("record_id") == record_id and source.get("dataset") == dataset:
                return {"text": row["text"], "source": source}
    raise KeyError(f"{record_id}: not found in {path}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset", help="Source directory name")
    parser.add_argument("--scope-file", type=Path, help="Choose a scope file when a source has multiple")
    parser.add_argument("--record-id", help="Show one scope row beside its prepared text")
    args = parser.parse_args()
    if not re.fullmatch(r"[A-Za-z0-9_-]+", args.dataset):
        parser.error("Invalid dataset name")
    source_dir = SOURCES / args.dataset
    files = sorted((source_dir / "scope").glob("short-text-scope.*.jsonl"))
    if args.scope_file:
        path = args.scope_file
    elif len(files) == 1:
        path = files[0]
    else:
        parser.error(f"Expected one scope file under {source_dir / 'scope'}; found {len(files)}. Use --scope-file")
    scopes = read_scope(path)
    if args.record_id:
        if args.record_id not in scopes:
            raise KeyError(f"{args.record_id}: not found in scope file")
        record = find_text(source_dir / "prepared" / "short-text.jsonl", args.record_id, args.dataset)
        print(json.dumps({**record, "scope": scopes[args.record_id]}, ensure_ascii=False, indent=2))
        return
    print(f"Records: {len(scopes)}")
    for field in FIELDS:
        counts = Counter(code for scope in scopes.values() for code in scope[field])
        missing = sum(not scope[field] for scope in scopes.values())
        print(f"{field}: {dict(sorted(counts.items()))}; unclassified={missing}")


if __name__ == "__main__":
    main()
