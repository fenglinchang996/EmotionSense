import torch
from torch.utils.data import DataLoader, TensorDataset

from taxonomy.encoding import map_labels, multi_hot

from .common import SPLITS_DIR, read_jsonl


def load_split(
    split_name: str, mapping: dict, source_to_target: dict[str, str]
) -> tuple[list[str], list[list[int]]]:
    target_labels = mapping["target_labels"]
    unmapped_sources = set(mapping["unmapped_sources"])
    path = SPLITS_DIR / f"short-text.{split_name}.jsonl"
    rows = read_jsonl(path)

    texts = []
    targets = []
    for row in rows:
        if row.get("taxonomy_version") != mapping["source_version"]:
            raise ValueError(
                f"{row['source']}: "
                f"taxonomy_version={row.get('taxonomy_version')!r}, "
                f"expected {mapping['source_version']!r}"
            )
        if row.get("kind") != "short_text" or len(row["units"]) != 1:
            raise ValueError(
                f"{row['source']}: expected kind='short_text' with exactly one unit"
            )
        unit = row["units"][0]
        texts.append(unit["text"])
        labels = [label for label in unit["labels"] if label not in unmapped_sources]
        mapped_labels = map_labels(labels, source_to_target)
        targets.append(multi_hot(mapped_labels, target_labels))

    return texts, targets


def make_loader(
    vectors: torch.Tensor,
    targets: list[list[int]],
    batch_size: int = 256,
    *,
    shuffle: bool = False,
) -> DataLoader:
    target_tensor = torch.tensor(targets, dtype=torch.float32)
    valid_mask = target_tensor.bool().any(dim=-1)

    dataset = TensorDataset(vectors[valid_mask], target_tensor[valid_mask])
    return DataLoader(dataset, batch_size=batch_size, shuffle=shuffle)
