from pathlib import Path

from data.common.processing import run_extract, text_sequence_key

from .common import EXTRACTED, SPLITS, STRUCTURED


def collapse_repeated_dialogue(units):
    texts = tuple(unit["text"] for unit in units)
    count = len(texts)

    for block_size in range(2, count // 2 + 1):
        if count % block_size != 0:
            continue

        block = texts[:block_size]
        repeats = count // block_size

        if block * repeats == texts:
            return units[:block_size]

    return units


def clean_record(record: dict) -> dict:
    units = collapse_repeated_dialogue(record["units"])
    return {
        **record,
        "units": [
            {**unit, "speaker_id": "A" if index % 2 == 0 else "B"}
            for index, unit in enumerate(units)
        ],
    }


def extract(structured: Path = STRUCTURED, output: Path = EXTRACTED):
    return run_extract(
        (structured / f"{split}.jsonl" for split in SPLITS),
        output,
        transform=clean_record,
        dedupe_key=text_sequence_key,
    )


if __name__ == "__main__":
    extract()
