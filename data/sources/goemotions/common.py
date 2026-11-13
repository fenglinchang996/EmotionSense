import json
from pathlib import Path

SOURCE_DIR = Path(__file__).resolve().parent
STRUCTURED = SOURCE_DIR / "structured"
EXTRACTED = SOURCE_DIR / "extracted.jsonl"
PREPARED = SOURCE_DIR / "prepared.jsonl"
SPLITS = ("train", "dev", "test")


def read_records(path: Path):
    with path.open(encoding="utf-8") as file:
        for line in file:
            yield json.loads(line)


def write_records(path: Path, records: list[dict]):
    with path.open("w", encoding="utf-8") as file:
        for record in records:
            line = json.dumps(record, ensure_ascii=False, separators=(",", ":"))
            file.write(line + "\n")
