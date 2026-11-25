"""Convert Blog-1K posts to article records with sentence units."""

import csv
import gzip
import html
import re
from pathlib import Path

from utils.jsonl import write_jsonl

from .common import RAW, STRUCTURED

SPACE = re.compile(r"\s+")
END = re.compile(r"[.!?…]+[\"'”’)]*(?=\s|$)")
TOKEN_BEFORE_DOT = re.compile(r"[A-Za-z][A-Za-z.]*$")
EMOTICON = re.compile(r"\s+[:;=]-?[)(DPp]")
WORD = re.compile(r"\w")
ABBREVIATIONS = {
    "mr", "mrs", "ms", "dr", "prof", "st", "jr", "sr", "vs", "etc",
    "e.g", "i.e", "u.s", "u.k",
}
SPLITS = {"train": "train", "validation": "dev", "test": "test"}


def normalize_text(raw_text: str) -> str:
    """Decode source HTML entities and normalize whitespace for segmentation."""
    return SPACE.sub(" ", html.unescape(raw_text)).strip()


def abbreviation_dot(text: str, match: re.Match[str]) -> bool:
    punctuation = match.group().rstrip("\"'”’)]")
    if punctuation != "." or match.end() == len(text):
        return False
    token = TOKEN_BEFORE_DOT.search(text[: match.start()])
    if token is None:
        return False
    preceding = token.group()
    if preceding.casefold() in ABBREVIATIONS:
        return True
    following = text[match.end() :].lstrip()
    return len(preceding) == 1 and preceding.isupper() and bool(
        following[:1].isupper()
    )


def sentence_spans(text: str) -> list[tuple[int, int]]:
    """Find sentence spans in normalized text, including their final punctuation."""
    spans = []
    start = 0
    for match in END.finditer(text):
        if match.start() < start or abbreviation_dot(text, match):
            continue
        end = match.end()
        trailing_emoticon = EMOTICON.match(text, end)
        if trailing_emoticon is not None:
            if trailing_emoticon.end() < len(text) and not text[
                trailing_emoticon.end()
            ].isspace():
                continue
            end = trailing_emoticon.end()
        if WORD.search(text[start:end]) is None:
            continue
        spans.append((start, end))
        start = end
        while start < len(text) and text[start].isspace():
            start += 1
    if start < len(text):
        if WORD.search(text[start:]) is not None:
            spans.append((start, len(text)))
        elif spans:
            spans[-1] = (spans[-1][0], len(text))
    return spans


def read_articles(raw: Path) -> list[dict]:
    records = []
    with gzip.open(raw, "rt", encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file)
        if reader.fieldnames != ["id", "text", "split"]:
            raise ValueError(f"{raw}: unexpected CSV columns: {reader.fieldnames}")
        for number, row in enumerate(reader, 1):
            author_id = row["id"]
            raw_text = row["text"]
            raw_split = row["split"]
            if not author_id or not author_id.isdecimal():
                raise ValueError(f"{raw}: row {number}: invalid author ID")
            if raw_split not in SPLITS:
                raise ValueError(f"{raw}: row {number}: invalid split")
            if raw_text is None:
                raise ValueError(f"{raw}: row {number}: missing text")
            text = normalize_text(raw_text)
            spans = sentence_spans(text)
            if not spans:
                raise ValueError(f"{raw}: row {number}: no sentence text")
            records.append(
                {
                    "source": {
                        "dataset": "blog1k",
                        "record_id": f"{author_id}/row-{number:06d}",
                    },
                    "kind": "article",
                    "source_split": SPLITS[raw_split],
                    "author_id": author_id,
                    "source_row": number,
                    "raw_text": raw_text,
                    "text": text,
                    "units": [
                        {
                            "text": text[start:end],
                            "speaker_id": None,
                            "original_labels": [],
                            "start": start,
                            "end": end,
                        }
                        for start, end in spans
                    ],
                }
            )
    return records


def structure(raw: Path = RAW, output: Path = STRUCTURED) -> dict[str, int]:
    records = read_articles(raw)
    for split in SPLITS.values():
        write_jsonl(
            output / f"{split}.jsonl",
            [record for record in records if record["source_split"] == split],
        )
    report = {"records": len(records), "units": sum(len(r["units"]) for r in records)}
    print(f"records: {report['records']}, units: {report['units']}, output: {output}")
    return report


if __name__ == "__main__":
    structure()
