"""Extract Chinese EmoBank text and scope evidence into short-text candidates."""

import csv
import json
import os
from pathlib import Path

SOURCE = Path(__file__).resolve().parent
RAW = SOURCE / "raw"
OUTPUT = SOURCE / "candidates" / "short-text.jsonl"


def source_rows() -> list[dict]:
    rows = []
    with (RAW / "CVAS_SD" / "CVAS_all.csv").open(encoding="utf-8-sig", newline="") as stream:
        for number, row in enumerate(csv.DictReader(stream, delimiter="\t"), 1):
            rows.append({
                "text": row["Text"],
                "source": {"dataset": "chinese_emobank", "record_id": f"CVAS-{number:04d}"},
                "scope_input": {"source_unit": "CVAS sentence dataset", "category": None},
            })

    cvat = {}
    files = [RAW / "CVAT_SD" / "CVAT_all_SD.csv"]
    files.extend(sorted((RAW / "CVAT_SD").glob("CVAT_[1-5]_SD.csv")))
    for path in files:
        with path.open(encoding="utf-8-sig", errors="replace", newline="") as stream:
            for row in csv.DictReader(stream, delimiter="\t"):
                number = row.get("No.")
                value = row.get("Text")
                if (
                    not number
                    or not number.isdigit()
                    or not value
                    or "\ufffd" in value
                    or any(item is None for item in row.values())
                ):
                    continue
                key = int(number)
                category = (row.get("Category") or "").strip().lower()
                if not category:
                    raise ValueError(f"CVAT category missing for No. {key}")
                if key in cvat and cvat[key] != (value, category):
                    raise ValueError(f"CVAT text or category differs for No. {key}")
                cvat.setdefault(key, (value, category))
    if set(cvat) != set(range(2969)):
        raise ValueError("CVAT records 0–2968 are not all recoverable")
    for number in sorted(cvat):
        text, category = cvat[number]
        rows.append({
            "text": text,
            "source": {"dataset": "chinese_emobank", "record_id": f"CVAT-{number:04d}"},
            "scope_input": {"source_unit": "CVAT text dataset", "category": category},
        })
    validate_candidates(rows)
    return rows


def validate_candidates(rows: list[dict]) -> None:
    if not rows:
        raise ValueError("No Chinese EmoBank candidates")
    ids = set()
    texts = set()
    for number, row in enumerate(rows, 1):
        location = f"candidate {number}"
        if not isinstance(row, dict) or set(row) != {"text", "source", "scope_input"}:
            raise ValueError(f"{location}: invalid candidate fields")
        text = row["text"]
        source = row["source"]
        evidence = row["scope_input"]
        if not isinstance(text, str) or not text.strip() or "\ufffd" in text:
            raise ValueError(f"{location}: invalid text")
        if (
            not isinstance(source, dict)
            or set(source) != {"dataset", "record_id"}
            or source["dataset"] != "chinese_emobank"
        ):
            raise ValueError(f"{location}: invalid source")
        record_id = source["record_id"]
        if not isinstance(record_id, str) or not record_id.startswith(("CVAS-", "CVAT-")):
            raise ValueError(f"{location}: invalid record Id")
        if not isinstance(evidence, dict) or set(evidence) != {"source_unit", "category"}:
            raise ValueError(f"{location}: invalid scope input")
        expected_unit = "CVAS sentence dataset" if record_id.startswith("CVAS-") else "CVAT text dataset"
        category = evidence["category"]
        if (
            evidence["source_unit"] != expected_unit
            or (record_id.startswith("CVAS-") and category is not None)
            or (record_id.startswith("CVAT-") and (not isinstance(category, str) or not category))
        ):
            raise ValueError(f"{location}: invalid source evidence")
        if record_id in ids or text in texts:
            raise ValueError(f"{location}: duplicate record Id or text")
        ids.add(record_id)
        texts.add(text)


def load_candidates() -> list[dict]:
    if not OUTPUT.exists():
        raise FileNotFoundError(f"Extract candidates first: {OUTPUT}")
    rows = [json.loads(line) for line in OUTPUT.read_text(encoding="utf-8").splitlines()]
    validate_candidates(rows)
    return rows


def main() -> None:
    rows = source_rows()
    content = "".join(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n" for row in rows)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    if not OUTPUT.exists() or OUTPUT.read_text(encoding="utf-8") != content:
        temporary = OUTPUT.with_suffix(".jsonl.tmp")
        temporary.write_text(content, encoding="utf-8")
        os.replace(temporary, OUTPUT)
    print(f"Extracted {len(rows)} candidates in {OUTPUT}")


if __name__ == "__main__":
    main()
