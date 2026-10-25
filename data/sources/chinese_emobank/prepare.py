"""Prepare Chinese EmoBank CVAS/CVAT rows as source-only short-text JSONL."""

import csv
import json
from pathlib import Path

SOURCE = Path(__file__).resolve().parent
RAW = SOURCE / "raw"
OUTPUT = SOURCE / "prepared" / "short-text.jsonl"


def source_rows() -> list[dict]:
    rows = []
    with (RAW / "CVAS_SD" / "CVAS_all.csv").open(encoding="utf-8-sig", newline="") as stream:
        for number, row in enumerate(csv.DictReader(stream, delimiter="\t"), 1):
            rows.append({"text": row["Text"], "source": {"dataset": "chinese_emobank", "record_id": f"CVAS-{number:04d}"}})

    cvat = {}
    files = [RAW / "CVAT_SD" / "CVAT_all_SD.csv"]
    files.extend(sorted((RAW / "CVAT_SD").glob("CVAT_[1-5]_SD.csv")))
    for path in files:
        with path.open(encoding="utf-8-sig", errors="replace", newline="") as stream:
            for row in csv.DictReader(stream, delimiter="\t"):
                number = row.get("No.")
                value = row.get("Text")
                if not number or not number.isdigit() or not value or "\ufffd" in value or any(item is None for item in row.values()):
                    continue
                key = int(number)
                if key in cvat and cvat[key] != value:
                    raise ValueError(f"CVAT text differs for No. {key}")
                cvat.setdefault(key, value)
    if set(cvat) != set(range(2969)):
        raise ValueError("CVAT records 0–2968 are not all recoverable")
    rows.extend({"text": cvat[number], "source": {"dataset": "chinese_emobank", "record_id": f"CVAT-{number:04d}"}} for number in sorted(cvat))

    if any(not row["text"].strip() for row in rows):
        raise ValueError("Source contains an empty text")
    if len({row["text"] for row in rows}) != len(rows):
        raise ValueError("Source texts are not unique; resolve duplicates before annotation")
    if len({row["source"]["record_id"] for row in rows}) != len(rows):
        raise ValueError("Source record IDs are not unique")
    return rows


def main() -> None:
    rows = source_rows()
    content = "".join(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n" for row in rows)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    if not OUTPUT.exists() or OUTPUT.read_text(encoding="utf-8") != content:
        OUTPUT.write_text(content, encoding="utf-8")
    print(f"Prepared {len(rows)} records in {OUTPUT}")


if __name__ == "__main__":
    main()
