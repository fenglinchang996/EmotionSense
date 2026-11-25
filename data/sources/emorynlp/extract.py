"""Keep scenes with individually attributed speech and convert their fields."""

from pathlib import Path

from data.common.processing import run_extract

from .common import EXTRACTED, SPLITS, STRUCTURED


def clean_record(record: dict) -> dict | None:
    utterances = record["utterances"]
    if any(
        len(utterance["speakers"]) > 1 or "#ALL#" in utterance["speakers"]
        for utterance in utterances
    ):
        return None

    return {
        "source": {"dataset": "emorynlp", "record_id": record["scene_id"]},
        "kind": "dialogue",
        "source_split": record["source_split"],
        "units": [
            {
                "text": utterance["transcript"],
                "speaker_id": utterance["speakers"][0],
                "original_labels": [utterance["emotion"]],
                "utterance_id": utterance["utterance_id"],
            }
            for utterance in utterances
        ],
    }


def dialogue_key(record: dict) -> tuple[tuple[str, str], ...]:
    return tuple((unit["speaker_id"], unit["text"]) for unit in record["units"])


def extract(structured: Path = STRUCTURED, output: Path = EXTRACTED):
    return run_extract(
        (structured / f"{split}.jsonl" for split in SPLITS),
        output,
        transform=clean_record,
        dedupe_key=dialogue_key,
    )


if __name__ == "__main__":
    extract()
