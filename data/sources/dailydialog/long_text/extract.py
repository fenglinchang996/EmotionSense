"""Keep the first complete dialogue in test, validation, train order."""

import json
import os
from pathlib import Path
import tempfile

from ..structure import ACTS, EMOTIONS

TASK_DIR = Path(__file__).resolve().parent
STRUCTURED = TASK_DIR.parent / "structured"
OUTPUT = TASK_DIR / "candidates.jsonl"
SPLITS = ("test", "validation", "train")


def read_records(path: Path, split: str):
    count = 0
    with path.open(encoding="utf-8") as stream:
        for number, line in enumerate(stream, 1):
            location = f"{path}:{number}"
            row = json.loads(line)
            if (
                not isinstance(row, dict)
                or set(row) != {"record_id", "units"}
                or row["record_id"] != f"{split}-{number:06d}"
                or not isinstance(row["units"], list)
                or not row["units"]
            ):
                raise ValueError(f"{location}: invalid structured record")
            for unit in row["units"]:
                if (
                    not isinstance(unit, dict)
                    or set(unit) != {"text", "emotion", "act"}
                    or not isinstance(unit["text"], str)
                    or not unit["text"]
                    or unit["text"] != unit["text"].strip()
                    or unit["emotion"] not in EMOTIONS.values()
                    or unit["act"] not in ACTS.values()
                ):
                    raise ValueError(f"{location}: invalid structured unit")
            count += 1
            yield row
    if not count:
        raise ValueError(f"{path}: empty structured input")


def extract(structured: Path = STRUCTURED, output: Path = OUTPUT) -> dict:
    seen = {}
    candidates = []
    duplicate_groups = set()
    emotion_conflicts = set()
    act_conflicts = set()
    report = {"splits": {}}
    for split in SPLITS:
        counts = {"input": 0, "kept": 0, "duplicates": 0}
        for row in read_records(structured / f"{split}.jsonl", split):
            counts["input"] += 1
            key = tuple(unit["text"] for unit in row["units"])
            if key in seen:
                first = seen[key]
                duplicate_groups.add(first["record_id"])
                for field, conflicts in (("emotion", emotion_conflicts), ("act", act_conflicts)):
                    if any(a[field] != b[field] for a, b in zip(first["units"], row["units"], strict=True)):
                        conflicts.add(first["record_id"])
                counts["duplicates"] += 1
                continue

            seen[key] = row
            candidates.append({
                "source": {"dataset": "dailydialog", "record_id": row["record_id"]},
                "kind": "dialogue",
                "source_split": "dev" if split == "validation" else split,
                "units": [{**unit, "speaker_id": None} for unit in row["units"]],
            })
            counts["kept"] += 1
        report["splits"][split] = counts

    report.update({
        "records": len(candidates),
        "units": sum(len(row["units"]) for row in candidates),
        "duplicate_groups": len(duplicate_groups),
        "emotion_conflict_groups": len(emotion_conflicts),
        "act_conflict_groups": len(act_conflicts),
    })
    content = "".join(
        json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n"
        for row in candidates
    ).encode("utf-8")
    # Finish reading and validating all inputs before replacing candidates.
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
    return report


if __name__ == "__main__":
    print(json.dumps(extract(), ensure_ascii=False, indent=2))
