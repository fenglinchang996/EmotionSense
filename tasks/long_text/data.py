import random
from collections.abc import Sequence
from functools import partial
from pathlib import Path

import torch
from torch.nn.utils.rnn import pad_sequence
from torch.utils.data import DataLoader, Dataset

from taxonomy.encoding import map_labels, multi_hot

from .common import read_jsonl


def encode_speaker_ids(speaker_ids: Sequence[str | int | None]) -> torch.Tensor:
    speaker_map = {}
    encoded = []

    for speaker_id in speaker_ids:
        if speaker_id not in speaker_map:
            speaker_map[speaker_id] = len(speaker_map)
        encoded.append(speaker_map[speaker_id])

    return torch.tensor(encoded, dtype=torch.long)


def build_speakers(rows: list[dict]) -> list[torch.Tensor]:
    speakers = []

    for row in rows:
        units = row["units"]
        speaker_ids = [unit.get("speaker_id") for unit in units]

        if row["kind"] == "dialogue":
            if any(speaker_id is None for speaker_id in speaker_ids):
                raise ValueError(
                    f"{row['source']}: dialogue contains missing speaker_id"
                )
        elif any(speaker_id is not None for speaker_id in speaker_ids):
            raise ValueError(
                f"{row['source']}: speaker_id should be None in short_text or article"
            )

        speakers.append(encode_speaker_ids(speaker_ids))

    return speakers


class SequenceDataset(Dataset):
    def __init__(
        self,
        vectors: list[torch.Tensor],
        targets: list[list[list[int]]],
        speakers: list[torch.Tensor],
    ) -> None:
        self.samples = [
            (
                sequence_vectors,
                torch.tensor(sequence_targets, dtype=torch.float32),
                sequence_speakers,
            )
            for sequence_vectors, sequence_targets, sequence_speakers in zip(
                vectors, targets, speakers, strict=True
            )
        ]

    def __len__(self):
        return len(self.samples)

    def __getitem__(self, index):
        return self.samples[index]


def load_split(
    splits_dir: Path, split_name: str, mapping: dict, source_to_target: dict[str, str]
) -> tuple[list[dict], list[list[list[int]]]]:
    target_labels = mapping["target_labels"]
    path = splits_dir / f"long-text.{split_name}.jsonl"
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
            # TODO: taxonomy-fine 與 mapping 定版後，恢復未知來源標籤報錯。
            labels = [label for label in unit["labels"] if label in source_to_target]
            mapped_labels = map_labels(labels, source_to_target)
            unit_targets.append(multi_hot(mapped_labels, target_labels))

        targets.append(unit_targets)

    return rows, targets


def get_indices(
    rows: list[dict],
    *,
    dataset: str = "",
    sample_rates: dict[str, float] | None = None,
    seed: int = 42,
) -> list[int]:
    groups = {}
    for index, row in enumerate(rows):
        source = row["source"]["dataset"]
        if not dataset or source == dataset:
            groups.setdefault(source, []).append(index)

    if not groups:
        raise ValueError(f"No data found: {dataset or 'all'}")

    rates = sample_rates or {}
    unknown = rates.keys() - groups.keys()
    if unknown:
        raise ValueError(f"Sampling sources not found: {sorted(unknown)}")

    selected = []
    for source, indices in sorted(groups.items()):
        rate = rates.get(source, 1.0)
        if not 0 < rate <= 1:
            raise ValueError(f"{source}: sample rate must be within (0, 1]")

        if rate == 1:
            selected.extend(indices)
            continue

        target = sum(len(rows[i]["units"]) for i in indices) * rate
        random.Random(f"{seed}:{source}").shuffle(indices)

        count = 0
        for index in indices:
            selected.append(index)
            count += len(rows[index]["units"])
            if count >= target:
                break

    return sorted(selected)


def collate_batch(batch, *, use_context: bool = True):
    sequence_vectors = []
    sequence_targets = []
    sequence_speakers = []
    sequence_input_masks = []

    for vectors, targets, speakers in batch:
        sequence_vectors.append(vectors)
        sequence_targets.append(targets)
        sequence_speakers.append(speakers)
        sequence_input_masks.append(torch.ones(len(vectors), dtype=torch.bool))

    if use_context:
        inputs = pad_sequence(sequence_vectors, batch_first=True)
        targets = pad_sequence(sequence_targets, batch_first=True)
        speakers = pad_sequence(sequence_speakers, batch_first=True, padding_value=-1)
        input_mask = pad_sequence(sequence_input_masks, batch_first=True)
    else:
        inputs = torch.cat(sequence_vectors).unsqueeze(1)
        targets = torch.cat(sequence_targets).unsqueeze(1)
        speakers = torch.cat(sequence_speakers).unsqueeze(1)
        input_mask = torch.cat(sequence_input_masks).unsqueeze(1)
    target_mask = input_mask & targets.bool().any(dim=-1)

    return inputs, targets, speakers, input_mask, target_mask


def make_loader(
    vectors: list[torch.Tensor],
    targets: list[list[list[int]]],
    speakers: list[torch.Tensor],
    batch_size: int = 32,
    *,
    shuffle: bool = False,
    use_context: bool = True,
) -> DataLoader:
    dataset = SequenceDataset(vectors, targets, speakers)
    return DataLoader(
        dataset,
        batch_size=batch_size,
        shuffle=shuffle,
        collate_fn=partial(collate_batch, use_context=use_context),
    )
