from pathlib import Path

import torch

from utils.hashing import file_sha256


def compute_pos_weight(
    data: list[list[int]],  # N * n_labels
    min_weight: float = 1.0,
    max_weight: float = 10.0,
) -> torch.Tensor:
    targets = torch.tensor(data, dtype=torch.float32)
    targets = targets[targets.bool().any(dim=-1)]

    positive = targets.sum(dim=0)
    if (positive == 0).any():
        raise ValueError(
            "No positive sample in training data, cannot calculate pos_weight"
        )
    negative = len(targets) - positive

    return (negative / positive).sqrt().clamp(min=min_weight, max=max_weight)


def get_data_metadata(split_paths: dict[str, Path]) -> dict:
    return {
        "split_sha256": {name: file_sha256(path) for name, path in split_paths.items()},
    }
