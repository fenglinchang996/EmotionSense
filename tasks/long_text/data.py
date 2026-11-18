import torch
from torch.nn.utils.rnn import pad_sequence
from torch.utils.data import DataLoader, Dataset

from taxonomy.encoding import map_labels, multi_hot

from .common import SPLITS_DIR, read_jsonl


class SequenceDataset(Dataset):
    def __init__(
        self, vectors: list[torch.Tensor], targets: list[list[list[int]]]
    ) -> None:
        self.samples = [
            (sequence_vectors, torch.tensor(sequence_targets, dtype=torch.float32))
            for sequence_vectors, sequence_targets in zip(vectors, targets, strict=True)
        ]

    def __len__(self):
        return len(self.samples)

    def __getitem__(self, index):
        return self.samples[index]


def load_split(
    split_name: str, mapping: dict, source_to_target: dict[str, str]
) -> tuple[list[dict], list[list[list[int]]]]:
    target_labels = mapping["target_labels"]
    unmapped_sources = set(mapping["unmapped_sources"])
    path = SPLITS_DIR / f"long-text.{split_name}.jsonl"
    rows = read_jsonl(path)

    targets = []
    for row in rows:
        if row.get("taxonomy_version") != mapping["source_version"]:
            raise ValueError(
                f"{row['source']}: "
                f"taxonomy_version={row.get('taxonomy_version')!r}, "
                f"expected {mapping['source_version']!r}"
            )

        unit_targets = []
        for unit in row["units"]:
            labels = [
                label for label in unit["labels"] if label not in unmapped_sources
            ]
            mapped_labels = map_labels(labels, source_to_target)
            unit_targets.append(multi_hot(mapped_labels, target_labels))

        targets.append(unit_targets)

    return rows, targets


def collate_batch(batch):
    sequence_vectors = []
    sequence_targets = []
    sequence_input_masks = []

    for vectors, targets in batch:
        sequence_vectors.append(vectors)
        sequence_targets.append(targets)
        sequence_input_masks.append(torch.ones(len(vectors), dtype=torch.bool))

    inputs = pad_sequence(sequence_vectors, batch_first=True)
    targets = pad_sequence(sequence_targets, batch_first=True)
    input_mask = pad_sequence(sequence_input_masks, batch_first=True)
    target_mask = input_mask & targets.bool().any(dim=-1)

    return inputs, targets, input_mask, target_mask


def make_loader(
    vectors: list[torch.Tensor],
    targets: list[list[list[int]]],
    batch_size: int = 32,
    *,
    shuffle: bool = False,
) -> DataLoader:
    dataset = SequenceDataset(vectors, targets)
    return DataLoader(
        dataset,
        batch_size=batch_size,
        shuffle=shuffle,
        collate_fn=collate_batch,
    )
