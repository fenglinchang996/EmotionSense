"""Combine DailyDialog split texts and source labels, trimming utterance edges."""

import json
import os
import tempfile
from pathlib import Path

from .common import SOURCE_DIR, STRUCTURED

RAW = SOURCE_DIR / "raw"
SPLITS = ("train", "validation", "test")
EMOTIONS = {
    "0": "no emotion",
    "1": "anger",
    "2": "disgust",
    "3": "fear",
    "4": "happiness",
    "5": "sadness",
    "6": "surprise",
}
ACTS = {"1": "inform", "2": "question", "3": "directive", "4": "commissive"}


def read_split(raw: Path, split: str) -> list[dict]:
    paths = [
        raw / split / name
        for name in (
            f"dialogues_{split}.txt",
            f"dialogues_emotion_{split}.txt",
            f"dialogues_act_{split}.txt",
        )
    ]
    columns = []
    for path in paths:
        with path.open(encoding="utf-8") as stream:
            columns.append([line.removesuffix("\n") for line in stream])
    counts = [len(column) for column in columns]
    if not counts[0] or len(set(counts)) != 1:
        details = ", ".join(
            f"{path.name}={count}" for path, count in zip(paths, counts)
        )
        raise ValueError(f"{split}: empty input or mismatched line counts: {details}")

    rows = []
    for number, (text, emotions, acts) in enumerate(zip(*columns, strict=True), 1):
        location = f"{paths[0]}:{number}"
        parts = text.split("__eou__")
        if len(parts) < 2 or parts[-1].strip():
            raise ValueError(f"{location}: missing final __eou__ or text after it")
        units = [part.strip() for part in parts[:-1]]
        if any(not unit for unit in units):
            raise ValueError(f"{location}: empty utterance")
        emotion_ids, act_ids = emotions.split(), acts.split()
        if len(units) != len(emotion_ids) or len(units) != len(act_ids):
            raise ValueError(
                f"{location}: utterances={len(units)}, emotions={len(emotion_ids)}, acts={len(act_ids)}"
            )
        unknown_emotions = set(emotion_ids) - EMOTIONS.keys()
        unknown_acts = set(act_ids) - ACTS.keys()
        if unknown_emotions or unknown_acts:
            raise ValueError(
                f"{location}: unknown emotion IDs {sorted(unknown_emotions)} or act IDs {sorted(unknown_acts)}"
            )
        rows.append(
            {
                "source": {
                    "dataset": "dailydialog",
                    "record_id": f"{split}-{number:06d}",
                },
                "kind": "dialogue",
                "source_split": "dev" if split == "validation" else split,
                "units": [
                    {
                        "text": unit,
                        "speaker_id": None,
                        "original_labels": [EMOTIONS[emotion]],
                        "act": ACTS[act],
                    }
                    for unit, emotion, act in zip(
                        units, emotion_ids, act_ids, strict=True
                    )
                ],
            }
        )
    return rows


def structure(raw: Path = RAW, output: Path = STRUCTURED) -> dict[str, dict[str, int]]:
    # Validate every split before changing any output.
    splits = {split: read_split(raw, split) for split in SPLITS}
    output.mkdir(parents=True, exist_ok=True)
    report = {}
    for split, rows in splits.items():
        path = output / f"{split}.jsonl"
        content = "".join(
            json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n"
            for row in rows
        )
        encoded = content.encode("utf-8")
        if not path.exists() or path.read_bytes() != encoded:
            temporary = None
            try:
                with tempfile.NamedTemporaryFile(
                    dir=output, prefix=f".{split}-", suffix=".tmp", delete=False
                ) as stream:
                    temporary = Path(stream.name)
                    stream.write(encoded)
                os.replace(temporary, path)
            finally:
                if temporary is not None:
                    temporary.unlink(missing_ok=True)
        report[split] = {
            "records": len(rows),
            "units": sum(len(row["units"]) for row in rows),
        }
    return report


if __name__ == "__main__":
    print(json.dumps(structure(), ensure_ascii=False, indent=2))
