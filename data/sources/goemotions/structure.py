import csv
from pathlib import Path

from utils.jsonl import write_jsonl

from .common import SOURCE_DIR, SPLITS, STRUCTURED

RAW = SOURCE_DIR / "raw"


def load_emotions(raw: Path) -> list[str]:
    emotions = (raw / "emotions.txt").read_text(encoding="utf-8").splitlines()
    return emotions


def read_split(raw: Path, split: str, emotions: list[str]) -> list[dict]:
    path = raw / f"{split}.tsv"
    rows = []

    with path.open(encoding="utf-8", newline="") as file:
        for text, raw_labels, record_id in csv.reader(file, delimiter="\t"):
            label_ids = [int(value) for value in raw_labels.split(",")]
            rows.append(
                {
                    "source": {"dataset": "goemotions", "record_id": record_id},
                    "kind": "short_text",
                    "source_split": split,
                    "units": [
                        {
                            "text": text,
                            "speaker_id": None,
                            "original_labels": [emotions[index] for index in label_ids],
                        }
                    ],
                }
            )
        return rows


def structure(raw: Path = RAW, output: Path = STRUCTURED) -> None:
    emotions = load_emotions(raw)
    output.mkdir(parents=True, exist_ok=True)

    for split in SPLITS:
        rows = read_split(raw, split, emotions)
        write_jsonl(output / f"{split}.jsonl", rows)
        print(f"{split}: {len(rows)}")


def main():
    structure()


if __name__ == "__main__":
    main()
