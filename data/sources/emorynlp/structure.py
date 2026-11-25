"""Flatten EmoryNLP episodes into scene records, preserving source fields."""

import json
from pathlib import Path

from utils.jsonl import write_jsonl

from .common import SOURCE_DIR, STRUCTURED

RAW = SOURCE_DIR / "raw"
SPLITS = {"trn": "train", "dev": "dev", "tst": "test"}


def read_split(raw: Path, split: str) -> list[dict]:
    path = raw / f"emotion-detection-{split}.json"
    with path.open(encoding="utf-8") as stream:
        data = json.load(stream)

    return [
        {
            "source_split": SPLITS[split],
            "season_id": data["season_id"],
            "episode_id": episode["episode_id"],
            **scene,
        }
        for episode in data["episodes"]
        for scene in episode["scenes"]
    ]


def structure(raw: Path = RAW, output: Path = STRUCTURED) -> dict[str, dict[str, int]]:
    # Read all splits before writing any output.
    splits = {target: read_split(raw, split) for split, target in SPLITS.items()}
    report = {
        split: {
            "records": len(rows),
            "utterances": sum(len(row["utterances"]) for row in rows),
        }
        for split, rows in splits.items()
    }
    for split, rows in splits.items():
        write_jsonl(output / f"{split}.jsonl", rows)
    return report


if __name__ == "__main__":
    print(json.dumps(structure(), ensure_ascii=False, indent=2))
