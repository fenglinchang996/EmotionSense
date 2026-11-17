from hashlib import sha256
from pathlib import Path

import sentence_transformers
import torch
import torch.nn.functional as F
from torch import nn, optim
from torch.nn.utils.rnn import pad_sequence
from torch.utils.data import DataLoader, Dataset

from taxonomy.encoding import map_labels, multi_hot
from utils import get_device
from utils.embeddinggemma import (
    CLASSIFICATION_PROMPT,
    MODEL_ID,
    MODEL_REVISION,
    load_encoder,
)

from .common import (
    ARTIFACTS_DIR,
    SPLIT_NAMES,
    SPLITS_DIR,
    get_checkpoint_path,
    load_config,
    load_mapping,
    read_jsonl,
)
from .embedding import get_vectors
from .model import SequenceClassifier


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


def load_training_data(mapping_name: str, mapping_version: str):
    mapping, source_to_target = load_mapping(mapping_name, mapping_version)
    target_labels = mapping["target_labels"]
    unmapped_sources = set(mapping["unmapped_sources"])

    splits = {}
    targets = {}

    for name in SPLIT_NAMES:
        path = SPLITS_DIR / f"long-text.{name}.jsonl"
        rows = read_jsonl(path)
        splits[name] = rows

        sequence_targets = []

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

            sequence_targets.append(unit_targets)

        targets[name] = sequence_targets

    return target_labels, splits, targets


def vector_cache_path(split_name: str) -> Path:
    return ARTIFACTS_DIR / f"long_text_{split_name}_vectors.pt"


def training_metadata(mapping_name: str, mapping_version: str) -> dict:
    mapping, _ = load_mapping(mapping_name, mapping_version)
    return {
        "split_sha256": {
            name: sha256(
                (SPLITS_DIR / f"long-text.{name}.jsonl").read_bytes()
            ).hexdigest()
            for name in SPLIT_NAMES
        },
        "mapping": mapping,
    }


def vector_metadata(split_name: str, dim: int) -> dict:
    split_path = SPLITS_DIR / f"long-text.{split_name}.jsonl"

    return {
        "split_mtime_ns": split_path.stat().st_mtime_ns,
        "model_id": MODEL_ID,
        "model_revision": MODEL_REVISION,
        "sentence_transformers_version": sentence_transformers.__version__,
        "prompt": CLASSIFICATION_PROMPT,
        "dim": dim,
        "dtype": "float32",
        "normalize_embeddings": True,
    }


def load_training_vectors(
    splits: dict[str, list[dict]],
    embedding_config: dict,
) -> dict[str, list[torch.Tensor]]:
    result = {}
    encoder = None

    for name in SPLIT_NAMES:
        path = vector_cache_path(name)
        metadata = vector_metadata(name, embedding_config["dim"])

        if path.exists():
            saved = torch.load(path, map_location="cpu", weights_only=True)
            if saved["metadata"] == metadata:
                result[name] = saved["vectors"]
                print(f"Loaded cached vectors: {path}")
                continue

        if encoder is None:
            encoder = load_encoder()

        vectors = get_vectors(
            splits[name],
            encoder,
            dim=embedding_config["dim"],
            batch_size=embedding_config["batch_size"],
            show_progress_bar=True,
        )

        path.parent.mkdir(parents=True, exist_ok=True)
        torch.save({"metadata": metadata, "vectors": vectors}, path)

        result[name] = vectors
        print(f"Saved vectors: {path}")

    return result


def compute_pos_weight(
    sequence_targets: list[list[list[int]]],
    min_weight: float = 1.0,
    max_weight: float = 10.0,
) -> torch.Tensor:
    targets = torch.tensor(
        [target for sequence in sequence_targets for target in sequence],
        dtype=torch.float32,
    )
    targets = targets[targets.bool().any(dim=-1)]

    positive = targets.sum(dim=0)
    if (positive == 0).any():
        raise ValueError("訓練資料有類別缺少正例，無法計算 pos_weight")

    negative = len(targets) - positive

    return (negative / positive).sqrt().clamp(min=min_weight, max=max_weight)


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


def make_loaders(vectors, targets, batch_size: int = 32):
    loaders = {}

    for name in SPLIT_NAMES:
        dataset = SequenceDataset(vectors[name], targets[name])

        loaders[name] = DataLoader(
            dataset,
            batch_size=batch_size,
            shuffle=(name == "train"),
            collate_fn=collate_batch,
        )

    return loaders


def compute_loss(
    logits: torch.Tensor,
    targets: torch.Tensor,
    target_mask: torch.Tensor,
    pos_weight: torch.Tensor | None = None,
) -> torch.Tensor:
    valid_logits = logits[target_mask]
    valid_targets = targets[target_mask]

    return F.binary_cross_entropy_with_logits(
        valid_logits, valid_targets, pos_weight=pos_weight
    )


def train_one_epoch(
    model: nn.Module,
    loader: DataLoader,
    optimizer: optim.Optimizer,
    device: torch.device,
    pos_weight: torch.Tensor | None = None,
) -> float:
    model.train()

    total_loss = 0.0
    total_units = 0

    for inputs, targets, input_mask, target_mask in loader:
        unit_count = target_mask.sum().item()
        if unit_count == 0:
            continue

        inputs = inputs.to(device)
        targets = targets.to(device)
        input_mask = input_mask.to(device)
        target_mask = target_mask.to(device)

        optimizer.zero_grad()

        logits = model(inputs, input_mask)
        loss = compute_loss(logits, targets, target_mask, pos_weight=pos_weight)

        loss.backward()
        optimizer.step()

        total_loss += loss.item() * unit_count
        total_units += unit_count

    if total_units == 0:
        raise ValueError("訓練資料沒有可用的映射答案")

    return total_loss / total_units


@torch.inference_mode()
def evaluate_loss(
    model: nn.Module,
    loader: DataLoader,
    device: torch.device,
    pos_weight: torch.Tensor | None = None,
) -> float:
    model.eval()

    total_loss = 0.0
    total_units = 0

    for inputs, targets, input_mask, target_mask in loader:
        unit_count = target_mask.sum().item()
        if unit_count == 0:
            continue

        inputs = inputs.to(device)
        targets = targets.to(device)
        input_mask = input_mask.to(device)
        target_mask = target_mask.to(device)

        logits = model(inputs, input_mask)
        loss = compute_loss(logits, targets, target_mask, pos_weight=pos_weight)

        total_loss += loss.item() * unit_count
        total_units += unit_count

    if total_units == 0:
        raise ValueError("驗證資料沒有可用的映射答案")

    return total_loss / total_units


def main():
    config = load_config()
    taxonomy_config = config["taxonomy"]
    train_config = config["train"]
    embedding_config = config["embedding"]
    epochs = train_config["epochs"]
    batch_size = train_config["batch_size"]

    device = torch.device(get_device())
    print(f"Device: {device}")

    data_metadata = training_metadata(
        taxonomy_config["mapping"], taxonomy_config["mapping_version"]
    )
    target_labels, splits, targets = load_training_data(
        taxonomy_config["mapping"], taxonomy_config["mapping_version"]
    )
    pos_weight = (
        compute_pos_weight(targets["train"]).to(device)
        if train_config["use_pos_weight"]
        else None
    )
    vectors = load_training_vectors(splits, embedding_config)
    loaders = make_loaders(vectors, targets, batch_size=batch_size)

    torch.manual_seed(train_config["seed"])

    model_config = {
        "n_labels": len(target_labels),
        "dim": embedding_config["dim"],
        **config["model"],
    }

    model = SequenceClassifier(**model_config).to(device)

    optimizer = optim.AdamW(
        model.parameters(),
        lr=train_config["learning_rate"],
        weight_decay=train_config["weight_decay"],
    )

    best_dev_loss = float("inf")
    checkpoint_path = get_checkpoint_path(config)
    checkpoint_path.parent.mkdir(parents=True, exist_ok=True)

    for epoch in range(1, epochs + 1):
        train_loss = train_one_epoch(
            model, loaders["train"], optimizer, device, pos_weight=pos_weight
        )
        dev_loss = evaluate_loss(model, loaders["dev"], device, pos_weight=pos_weight)

        print(
            f"Epoch {epoch:02d}/{epochs} "
            f"train_loss={train_loss:.4f} "
            f"dev_loss={dev_loss:.4f}"
        )

        if dev_loss < best_dev_loss:
            best_dev_loss = dev_loss

            torch.save(
                {
                    "model_state": model.state_dict(),
                    "taxonomy_config": taxonomy_config,
                    "embedding_config": embedding_config,
                    "train_config": train_config,
                    "model_config": model_config,
                    "target_labels": target_labels,
                    "data_metadata": data_metadata,
                    "epoch": epoch,
                    "dev_loss": dev_loss,
                },
                checkpoint_path,
            )
            print(f"Saved best model: {checkpoint_path}")


if __name__ == "__main__":
    main()
