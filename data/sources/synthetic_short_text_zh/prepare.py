"""Prepare synthetic_short_text_zh raw batches into prepared/short-text.jsonl.

Run from the project root:
    uv run python -m data.sources.synthetic_short_text_zh.prepare
"""

import json
from pathlib import Path

SOURCE_DIR = Path(__file__).resolve().parent
BATCHES_DIR = SOURCE_DIR / "raw" / "batches"
OUTPUT = SOURCE_DIR / "prepared" / "short-text.jsonl"
DATASET_NAME = "synthetic_short_text_zh"

VALID_FORMATS = {f"F{i:02d}" for i in range(1, 10)}
VALID_GENRES = {f"G{i:02d}" for i in range(1, 8)}
VALID_TOPICS = {f"T{i:02d}" for i in range(1, 15)}


def validate_scope(scope: object, location: str) -> dict:
    if not isinstance(scope, dict) or set(scope) != {"formats", "genres", "topics", "classified_by"}:
        raise ValueError(f"{location}: invalid scope keys")
    for field, valid_set in (
        ("formats", VALID_FORMATS),
        ("genres", VALID_GENRES),
        ("topics", VALID_TOPICS),
    ):
        values = scope[field]
        if (
            not isinstance(values, list)
            or not values
            or any(v not in valid_set for v in values)
            or len(values) != len(set(values))
        ):
            raise ValueError(f"{location}: invalid scope.{field}: {values}")
    classified_by = scope["classified_by"]
    if (
        not isinstance(classified_by, dict)
        or set(classified_by) != {"formats", "genres", "topics"}
        or any(classified_by[k] != "rule" for k in ("formats", "genres", "topics"))
    ):
        raise ValueError(f"{location}: scope.classified_by must be 'rule' for all three axes")
    return scope


def load_raw_batches() -> list[dict]:
    if not BATCHES_DIR.exists():
        raise FileNotFoundError(f"Missing raw batches directory: {BATCHES_DIR}")
    batch_files = sorted(BATCHES_DIR.glob("batch_*.jsonl"))
    if not batch_files:
        raise FileNotFoundError(f"No batch_*.jsonl files found in {BATCHES_DIR}")

    rows = []
    seen_texts: dict[str, str] = {}
    seen_ids: dict[str, str] = {}

    for path in batch_files:
        for line_no, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if not line.strip():
                continue
            location = f"{path}:{line_no}"
            entry = json.loads(line)
            record_id = entry.get("record_id")
            text = entry.get("text")
            if not isinstance(record_id, str) or not record_id.strip():
                raise ValueError(f"{location}: missing or invalid record_id")
            if not isinstance(text, str) or not text.strip():
                raise ValueError(f"{location}: missing or empty text")
            text = text.strip()
            if "\ufffd" in text:
                raise ValueError(f"{location}: text contains replacement character")
            if record_id in seen_ids:
                raise ValueError(f"{location}: duplicate record_id {record_id} (first at {seen_ids[record_id]})")
            if text in seen_texts:
                raise ValueError(f"{location}: duplicate text (first at {seen_texts[text]}): {text[:50]}")
            scope = validate_scope(entry.get("scope"), location)

            seen_ids[record_id] = location
            seen_texts[text] = location
            rows.append(
                {
                    "text": text,
                    "source": {"dataset": DATASET_NAME, "record_id": record_id},
                    "scope": scope,
                }
            )
    return rows


def main() -> None:
    rows = load_raw_batches()
    content = "".join(
        json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n"
        for row in rows
    )
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    if not OUTPUT.exists() or OUTPUT.read_text(encoding="utf-8") != content:
        OUTPUT.write_text(content, encoding="utf-8")
    print(f"Prepared {len(rows)} records in {OUTPUT}")


if __name__ == "__main__":
    main()
