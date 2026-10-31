"""Validate DailyDialog candidates and prepare complete, unlabelled dialogues."""

import argparse
import json
import os
from pathlib import Path
import re
import tempfile

from ..structure import ACTS, EMOTIONS

TASK_DIR = Path(__file__).resolve().parent
CANDIDATES = TASK_DIR / "candidates.jsonl"
OUTPUT = TASK_DIR / "prepared.jsonl"
SOURCE_SPLITS = {"train": "train", "validation": "dev", "test": "test"}


def load_candidates(path: Path) -> list[dict]:
    if not path.exists():
        raise FileNotFoundError(f"Extract candidates first: {path}")
    rows = []
    ids = set()
    dialogues = set()
    with path.open(encoding="utf-8") as stream:
        for number, line in enumerate(stream, 1):
            location = f"{path}:{number}"
            row = json.loads(line)
            if (
                not isinstance(row, dict)
                or set(row) != {"source", "kind", "source_split", "units"}
                or row["kind"] != "dialogue"
                or not isinstance(row["units"], list)
                or not row["units"]
            ):
                raise ValueError(f"{location}: invalid candidate fields")
            source = row["source"]
            if (
                not isinstance(source, dict)
                or set(source) != {"dataset", "record_id"}
                or source["dataset"] != "dailydialog"
                or not isinstance(source["record_id"], str)
            ):
                raise ValueError(f"{location}: invalid source")
            record_id = source["record_id"]
            match = re.fullmatch(r"(train|validation|test)-([0-9]{6})", record_id)
            if (
                match is None
                or int(match[2]) == 0
                or row["source_split"] != SOURCE_SPLITS[match[1]]
            ):
                raise ValueError(f"{location}: invalid record ID or source_split")
            for unit in row["units"]:
                if (
                    not isinstance(unit, dict)
                    or set(unit) != {"text", "speaker_id", "emotion", "act"}
                    or not isinstance(unit["text"], str)
                    or not unit["text"]
                    or unit["text"] != unit["text"].strip()
                    or unit["speaker_id"] is not None
                    or unit["emotion"] not in EMOTIONS.values()
                    or unit["act"] not in ACTS.values()
                ):
                    raise ValueError(f"{location}: invalid candidate unit")
            dialogue = tuple(unit["text"] for unit in row["units"])
            if record_id in ids or dialogue in dialogues:
                raise ValueError(f"{location}: duplicate record ID or complete dialogue")
            ids.add(record_id)
            dialogues.add(dialogue)
            rows.append(row)
    if not rows:
        raise ValueError(f"{path}: empty candidates")
    return rows


def prepare(candidates: Path = CANDIDATES, output: Path = OUTPUT) -> dict:
    rows = [
        {
            "source": row["source"],
            "kind": row["kind"],
            "source_split": row["source_split"],
            "units": [
                {"text": unit["text"], "speaker_id": unit["speaker_id"]}
                for unit in row["units"]
            ],
        }
        for row in load_candidates(candidates)
    ]
    content = "".join(
        json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n"
        for row in rows
    ).encode("utf-8")
    # All input validation finishes before the existing prepared file is touched.
    output.parent.mkdir(parents=True, exist_ok=True)
    if not output.exists() or output.read_bytes() != content:
        temporary = None
        try:
            with tempfile.NamedTemporaryFile(dir=output.parent, suffix=".jsonl.tmp", delete=False) as stream:
                temporary = Path(stream.name)
                stream.write(content)
            os.replace(temporary, output)
        finally:
            if temporary is not None:
                temporary.unlink(missing_ok=True)
    return {
        "records": len(rows),
        "units": sum(len(row["units"]) for row in rows),
        "splits": {
            split: sum(row["source_split"] == split for row in rows)
            for split in ("train", "dev", "test")
        },
    }


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args(argv)
    print(json.dumps(prepare(), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
