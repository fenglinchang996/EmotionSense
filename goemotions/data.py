"""Read and validate the official GoEmotions consensus splits."""

import csv
import hashlib
import json
import random
from pathlib import Path

import torch

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "raw" / "goemotions"
SEED = 42


def source_hash(filename: str) -> str:
    digest = hashlib.sha256((DATA / filename).read_bytes()).hexdigest()
    manifest = json.loads((ROOT / "data" / "source_manifest.json").read_text())
    if digest != manifest["goemotions"]["expected_sha256"][filename]:
        raise ValueError(f"Source checksum mismatch: {filename}")
    return digest


def read_split(filename: str, n_labels: int) -> list[dict]:
    rows = []
    seen = set()
    with (DATA / filename).open(encoding="utf-8", newline="") as stream:
        for line_no, columns in enumerate(csv.reader(stream, delimiter="\t"), 1):
            if len(columns) != 3:
                raise ValueError(f"{filename}:{line_no}: expected three columns")
            text, raw_labels, comment_id = columns
            label_ids = tuple(int(value) for value in raw_labels.split(","))
            if not text or not comment_id or not label_ids:
                raise ValueError(f"{filename}:{line_no}: empty field")
            if any(label < 0 or label >= n_labels for label in label_ids):
                raise ValueError(f"{filename}:{line_no}: invalid label ID")
            if len(set(label_ids)) != len(label_ids) or comment_id in seen:
                raise ValueError(f"{filename}:{line_no}: duplicate label or comment ID")
            seen.add(comment_id)
            rows.append({"text": text, "labels": label_ids, "id": comment_id})
    return rows


def load_splits(*names: str) -> tuple[list[str], dict[str, list[dict]]]:
    labels = (DATA / "emotions.txt").read_text(encoding="utf-8").splitlines()
    if len(labels) != 28 or len(set(labels)) != 28:
        raise ValueError("Expected 28 unique GoEmotions labels")
    source_hash("emotions.txt")
    splits = {}
    ids = set()
    for name in names:
        filename = f"{name}.tsv"
        source_hash(filename)
        rows = read_split(filename, len(labels))
        current = {row["id"] for row in rows}
        if ids & current:
            raise ValueError("GoEmotions split comment IDs overlap")
        ids |= current
        splits[name] = rows
    if "test" in splits and len(splits["test"]) != 5427:
        raise ValueError("Unexpected official test split size")
    return labels, splits


def sample_rows(rows: list[dict], count: int) -> list[dict]:
    indices = sorted(random.Random(SEED).sample(range(len(rows)), count))
    return [rows[index] for index in indices]


def targets(rows: list[dict], n_labels: int) -> torch.Tensor:
    result = torch.zeros((len(rows), n_labels), dtype=torch.float32)
    for index, row in enumerate(rows):
        result[index, list(row["labels"])] = 1.0
    return result


def ekman_groups(labels: list[str]) -> dict[str, list[int]]:
    """Map all 28 fine labels to the official six Ekman groups plus neutral."""
    source_hash("ekman_mapping.json")
    mapping = json.loads((DATA / "ekman_mapping.json").read_text(encoding="utf-8"))
    if set(mapping) != {"anger", "disgust", "fear", "joy", "sadness", "surprise"}:
        raise ValueError("Unexpected Ekman group names")
    mapping["neutral"] = ["neutral"]
    members = [label for group in mapping.values() for label in group]
    if len(members) != len(labels) or set(members) != set(labels):
        raise ValueError("Ekman mapping must cover each fine label exactly once")
    return {group: [labels.index(label) for label in group_labels]
            for group, group_labels in mapping.items()}
