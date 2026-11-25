import re
from pathlib import Path

from data.common.processing import run_extract, text_sequence_key

from .common import EXTRACTED, SPLITS, STRUCTURED

URL_LINK = re.compile(r"\s*\burlLink\b")
URL = re.compile(r"\s*(?<!\w)(?:https?://|www\.)[^\s<>\"'“”‘’]+", re.IGNORECASE)
CONTROL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
SPACE = re.compile(r"\s+")


def remove_url(match: re.Match[str]) -> str:
    """Keep sentence punctuation and unmatched closing brackets after a URL."""
    url = match.group().lstrip()
    end = len(url)
    opening = {")": "(", "]": "[", "}": "{"}
    while end:
        last = url[end - 1]
        if last in ".,!?;:…":
            end -= 1
        elif last in opening and url[:end].count(last) > url[:end].count(opening[last]):
            end -= 1
        else:
            break
    return url[end:]


def clean_record(record: dict) -> dict | None:
    units = []
    for unit in record["units"]:
        text = CONTROL.sub("", unit["text"])
        text = URL_LINK.sub("", text)
        text = URL.sub(remove_url, text)
        text = SPACE.sub(" ", text).strip()
        if text:
            units.append({**unit, "text": text})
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
