"""Extract generated short texts and blueprint scope into candidates."""

import json
import os
from pathlib import Path

from data.common.scope_decisions import validate_scope

SOURCE = Path(__file__).resolve().parent
BATCHES_DIR = SOURCE / "raw" / "batches"
OUTPUT = SOURCE / "candidates" / "short-text.jsonl"
DATASET_NAME = "synthetic_short_text_zh"


def validate_candidate(row: dict, location: str) -> None:
    if not isinstance(row, dict) or set(row) != {"text", "source", "scope_input"}:
        raise ValueError(f"{location}: invalid candidate fields")
    text = row["text"]
    source = row["source"]
    if not isinstance(text, str) or not text.strip() or "\ufffd" in text:
        raise ValueError(f"{location}: invalid text")
    if (
        not isinstance(source, dict)
        or set(source) != {"dataset", "record_id"}
        or source["dataset"] != DATASET_NAME
        or not isinstance(source["record_id"], str)
        or not source["record_id"].strip()
    ):
        raise ValueError(f"{location}: invalid source")
    scope = row["scope_input"]
    if not isinstance(scope, dict) or set(scope) != {"formats", "genres", "topics"}:
        raise ValueError(f"{location}: invalid scope input")
    validate_scope({**scope, "classified_by": {field: "rule" for field in scope}}, location)
    if any(not scope[field] for field in ("formats", "genres", "topics")):
        raise ValueError(f"{location}: synthetic scope must be complete")


def load_raw_batches() -> list[dict]:
    if not BATCHES_DIR.exists():
        raise FileNotFoundError(f"Missing raw batches directory: {BATCHES_DIR}")
    batch_files = sorted(BATCHES_DIR.glob("batch_*.jsonl"))
    if not batch_files:
        raise FileNotFoundError(f"No batch_*.jsonl files found in {BATCHES_DIR}")
    rows = []
    seen_ids = set()
    seen_texts = set()
    for path in batch_files:
        for line_no, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if not line.strip():
                continue
            location = f"{path}:{line_no}"
            entry = json.loads(line)
            record_id = entry.get("record_id")
            text = entry.get("text")
            raw_scope = validate_scope(entry.get("scope"), location)
            if any(not raw_scope[field] for field in ("formats", "genres", "topics")) or any(
                raw_scope["classified_by"][field] != "rule" for field in ("formats", "genres", "topics")
            ):
                raise ValueError(f"{location}: blueprint scope must be complete and rule-based")
            row = {
                "text": text.strip() if isinstance(text, str) else text,
                "source": {"dataset": DATASET_NAME, "record_id": record_id},
                "scope_input": {field: raw_scope[field] for field in ("formats", "genres", "topics")},
            }
            validate_candidate(row, location)
            if record_id in seen_ids or row["text"] in seen_texts:
                raise ValueError(f"{location}: duplicate record Id or text")
            seen_ids.add(record_id)
            seen_texts.add(row["text"])
            rows.append(row)
    if not rows:
        raise ValueError("No synthetic candidates")
    return rows


def load_candidates() -> list[dict]:
    if not OUTPUT.exists():
        raise FileNotFoundError(f"Extract candidates first: {OUTPUT}")
    rows = []
    seen_ids = set()
    seen_texts = set()
    with OUTPUT.open(encoding="utf-8") as stream:
        for number, line in enumerate(stream, 1):
            row = json.loads(line)
            validate_candidate(row, f"{OUTPUT}:{number}")
            record_id = row["source"]["record_id"]
            if record_id in seen_ids or row["text"] in seen_texts:
                raise ValueError(f"{OUTPUT}:{number}: duplicate record Id or text")
            seen_ids.add(record_id)
            seen_texts.add(row["text"])
            rows.append(row)
    if not rows:
        raise ValueError(f"No candidates in {OUTPUT}")
    return rows


def main() -> None:
    rows = load_raw_batches()
    content = "".join(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n" for row in rows)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    if not OUTPUT.exists() or OUTPUT.read_text(encoding="utf-8") != content:
        temporary = OUTPUT.with_suffix(".jsonl.tmp")
        temporary.write_text(content, encoding="utf-8")
        os.replace(temporary, OUTPUT)
    print(f"Extracted {len(rows)} candidates in {OUTPUT}")


if __name__ == "__main__":
    main()
