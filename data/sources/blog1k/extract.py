import re
from collections import Counter
from pathlib import Path

from data.common.processing import text_sequence_key, write_output
from utils.jsonl import read_jsonl

from .common import EXTRACTED, STRUCTURED

URL_LINK = re.compile(r"\s*\burlLink\b")
URL = re.compile(r"\s*(?<!\w)(?:https?://|www\.)[^\s<>\"'“”‘’]+", re.IGNORECASE)
CONTROL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
SPACE = re.compile(r"\s+")
SPLIT_PRIORITY = {"test": 0, "dev": 1, "train": 2}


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
    # A single source file contains all splits; sort stably before choosing copies.
    articles = sorted(
        read_jsonl(structured), key=lambda record: SPLIT_PRIORITY[record["source_split"]]
    )
    counts = Counter(input=len(articles), skipped=0, duplicate=0)
    records = []
    seen = set()
    for article in articles:
        record = clean_record(article)
        if record is None:
            counts["skipped"] += 1
            continue
        key = text_sequence_key(record)
        if key in seen:
            counts["duplicate"] += 1
            continue
        seen.add(key)
        records.append(record)
    return write_output(output, records, counts)


if __name__ == "__main__":
    extract()
