"""Shared task annotation merging and record-level splitting."""

import hashlib
from pathlib import Path

from utils.jsonl import read_jsonl, write_jsonl

SPLIT_NAMES = ("train", "dev", "test")


def sequence_key(record: dict) -> tuple:
    speakers = {}
    units = []
    for unit in record["units"]:
        speaker = unit["speaker_id"]
        # Normalize identities within each record; unknown speakers stay unknown.
        speaker_index = (
            None if speaker is None else speakers.setdefault(speaker, len(speakers))
        )
        units.append((unit["text"], speaker_index))
    return record["kind"], tuple(units)


def merge_annotations(
    sources_dir: Path, datasets: list[str], output_path: Path
) -> int:
    seen = set()
    records = []
    for dataset in datasets:
        for record in read_jsonl(sources_dir / dataset / "annotations.jsonl"):
            key = sequence_key(record)
            if key in seen:
                continue
            seen.add(key)
            records.append(record)
    write_jsonl(output_path, records)
    return len(records)


def assign_split(source: dict) -> str:
    key = f"{source['dataset']}:{source['record_id']}".encode()
    bucket = int.from_bytes(hashlib.sha256(key).digest(), "big") % 10
    if bucket < 8:
        return "train"
    if bucket == 8:
        return "dev"
    return "test"


def make_splits(rows: list[dict]) -> dict[str, list[dict]]:
    splits = {name: [] for name in SPLIT_NAMES}
    for row in rows:
        split_name = row.get("source_split")
        if split_name is None:
            split_name = assign_split(row["source"])
        if split_name not in splits:
            raise ValueError(f"{row['source']}: invalid source_split={split_name!r}")
        splits[split_name].append(row)
    return splits


def write_splits(
    splits: dict[str, list[dict]], output_dir: Path, prefix: str
) -> None:
    for name in SPLIT_NAMES:
        path = output_dir / f"{prefix}.{name}.jsonl"
        rows = splits[name]
        write_jsonl(path, rows)
        print(f"{name}: {len(rows)} records -> {path}")
