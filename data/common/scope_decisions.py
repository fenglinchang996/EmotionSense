"""Validate and reuse scope decisions saved against exact candidate inputs."""

import json
from pathlib import Path

FIELDS = {
    "formats": {f"F{i:02d}" for i in range(1, 10)},
    "genres": {f"G{i:02d}" for i in range(1, 8)},
    "topics": {f"T{i:02d}" for i in range(1, 15)},
}


def validate_model_scope(scope: object, location: str) -> dict:
    if not isinstance(scope, dict) or set(scope) != set(FIELDS):
        raise ValueError(f"{location}: invalid model scope fields")
    for field, valid in FIELDS.items():
        values = scope[field]
        if (
            not isinstance(values, list)
            or any(not isinstance(code, str) or code not in valid for code in values)
            or len(values) != len(set(values))
        ):
            raise ValueError(f"{location}: invalid {field}")
    return scope


def read_decisions(path: Path, candidates: list[dict]) -> dict[str, dict]:
    """Reject stale inputs and return saved decisions indexed by stable record Id."""
    by_id = {row["source"]["record_id"]: row for row in candidates}
    if len(by_id) != len(candidates):
        raise ValueError("Duplicate candidate record Id")
    if not path.exists():
        return {}
    decisions = {}
    with path.open(encoding="utf-8") as stream:
        for number, line in enumerate(stream, 1):
            location = f"{path}:{number}"
            entry = json.loads(line)
            if not isinstance(entry, dict) or set(entry) != {"record_id", "input", "scope"}:
                raise ValueError(f"{location}: invalid decision fields")
            record_id = entry["record_id"]
            if not isinstance(record_id, str) or record_id in decisions or record_id not in by_id:
                raise ValueError(f"{location}: unknown or duplicate record Id")
            if entry["input"] != by_id[record_id]:
                raise ValueError(f"{location}: candidate input changed for {record_id}")
            validate_model_scope(entry["scope"], location)
            decisions[record_id] = entry
    return decisions


def append_decisions(path: Path, entries: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as stream:
        for entry in entries:
            stream.write(json.dumps(entry, ensure_ascii=False, separators=(",", ":")) + "\n")
