"""Shared extraction and preparation for records with sequence-format core fields."""

from collections import Counter
from collections.abc import Callable, Hashable, Iterable
from pathlib import Path
from random import Random
from typing import Annotated, Literal, Self

from pydantic import BaseModel, Field, model_validator

from utils.jsonl import read_jsonl, write_jsonl

NonBlank = Annotated[str, Field(pattern=r"\S")]


class Source(BaseModel):
    dataset: NonBlank
    record_id: NonBlank


class Unit(BaseModel):
    text: NonBlank
    speaker_id: str | None
    original_labels: list[str]


class PreparedRecord(BaseModel):
    source: Source
    kind: Literal["short_text", "dialogue", "article"]
    source_split: Literal["train", "dev", "test"] | None = None
    units: list[Unit] = Field(min_length=1)

    @model_validator(mode="after")
    def check_sequence(self) -> Self:
        if self.kind == "short_text" and len(self.units) != 1:
            raise ValueError("short_text requires exactly one unit")

        return self


def text_sequence_key(record: dict) -> tuple[str, ...]:
    return tuple(unit["text"] for unit in record["units"])


def write_output(output: Path, records: list[dict], counts: Counter) -> Counter:
    write_jsonl(output, records)
    counts["records"] = len(records)
    counts["units"] = sum(len(record["units"]) for record in records)
    print(", ".join(f"{key}: {value}" for key, value in counts.items()))
    print(f"Output: {output}")
    return counts


def run_extract(
    inputs: Iterable[Path],
    output: Path,
    *,
    transform: Callable[[dict], dict | None],
    dedupe_key: Callable[[dict], Hashable] | None = None,
) -> Counter:
    """Transform in input order; optionally keep the first record for each key."""
    seen = set()
    records = []
    counts = Counter(input=0, skipped=0, duplicate=0)
    for path in inputs:
        for record in read_jsonl(path):
            counts["input"] += 1
            record = transform(record)
            if record is None:
                counts["skipped"] += 1
                continue
            if dedupe_key is not None:
                key = dedupe_key(record)
                if key in seen:
                    counts["duplicate"] += 1
                    continue
                seen.add(key)
            records.append(record)
    return write_output(output, records, counts)


def prepared_record(record: dict) -> dict:
    prepared = PreparedRecord.model_validate(record, strict=True)
    return prepared.model_dump()


def run_prepare(
    input_path: Path, output: Path, *, shuffle_seed: int | None = None
) -> Counter:
    records = []
    seen = set()
    for number, record in enumerate(read_jsonl(input_path), 1):
        try:
            prepared = prepared_record(record)
            source = prepared["source"]
            key = (source["dataset"], source["record_id"])
            if key in seen:
                raise ValueError(f"duplicate source ID: {key}")
        except ValueError as error:
            raise ValueError(f"{input_path}:{number}: {error}") from error
        seen.add(key)
        records.append(prepared)
    if shuffle_seed is not None:
        Random(shuffle_seed).shuffle(records)
    return write_output(output, records, Counter(input=len(records)))
