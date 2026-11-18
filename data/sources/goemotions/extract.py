from pathlib import Path

from data.common.processing import run_extract, text_sequence_key

from .common import EXTRACTED, SPLITS, STRUCTURED


def clean_record(record: dict) -> dict | None:
    units = [
        {**unit, "text": unit["text"].strip()}
        for unit in record["units"]
        if unit["text"].strip()
    ]
    return {**record, "units": units} if units else None


def extract(structured: Path = STRUCTURED, output: Path = EXTRACTED):
    return run_extract(
        (structured / f"{split}.jsonl" for split in SPLITS),
        output,
        transform=clean_record,
        dedupe_key=text_sequence_key,
    )


if __name__ == "__main__":
    extract()
