"""Training helpers for GoEmotions experiments."""

import random
from pathlib import Path

import torch

from data.sources.goemotions.reader import DATA, ekman_groups, load_splits, read_split, source_hash

ROOT = Path(__file__).resolve().parent.parent
SEED = 42


def sample_rows(rows: list[dict], count: int) -> list[dict]:
    indices = sorted(random.Random(SEED).sample(range(len(rows)), count))
    return [rows[index] for index in indices]


def targets(rows: list[dict], n_labels: int) -> torch.Tensor:
    result = torch.zeros((len(rows), n_labels), dtype=torch.float32)
    for index, row in enumerate(rows):
        result[index, list(row["labels"])] = 1.0
    return result
