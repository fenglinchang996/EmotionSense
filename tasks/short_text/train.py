from pathlib import Path

import torch
import torch.nn.functional as F
from torch import nn, optim
from torch.utils.data import DataLoader, TensorDataset

from tasks.short_text.common import (
    ARTIFACTS_DIR,
    SPLIT_NAMES,
    SPLITS_DIR,
    get_checkpoint_path,
    load_config,
    load_mapping,
    read_jsonl,
)
from tasks.short_text.embedding import get_vector_metadata, get_vectors
from taxonomy.encoding import map_labels, multi_hot
from utils.device import get_device
from utils.embeddinggemma import load_encoder

from .model import Classifier


def load_training_data(mapping_name: str, mapping_version: str):
    mapping, source_to_target = load_mapping(mapping_name, mapping_version)
    target_labels = mapping["target_labels"]
    unmapped_sources = set(mapping["unmapped_sources"])

    inputs = {}
    targets = {}

    for name in SPLIT_NAMES:
        path = SPLITS_DIR / f"short-text.{name}.jsonl"
        rows = read_jsonl(path)

        texts = []
        expected = []
        for row in rows:
            if row.get("taxonomy_version") != mapping["source_version"]:
                raise ValueError(
                    f"{row['source']}: "
                    f"taxonomy_version={row.get('taxonomy_version')!r}, "
                    f"expected {mapping['source_version']!r}"
                )

            unit = row["units"][0]
            texts.append(unit["text"])
            labels = [
                label for label in unit["labels"] if label not in unmapped_sources
            ]
            mapped_labels = map_labels(labels, source_to_target)
            expected.append(multi_hot(mapped_labels, target_labels))

        inputs[name] = texts
        targets[name] = expected

    return target_labels, inputs, targets


def vector_cache_path(split_name: str) -> Path:
    return ARTIFACTS_DIR / f"short_text_{split_name}_vector.pt"


def load_training_vectors(
    inputs: dict[str, list[str]], embedding_config: dict
) -> dict[str, torch.Tensor]:
    result = {}
    encoder = None
    dim = embedding_config["dim"]

    for name in SPLIT_NAMES:
        texts = inputs[name]
        path = vector_cache_path(name)
        metadata = get_vector_metadata(texts, dim)
        if path.exists():
            saved = torch.load(path, map_location="cpu", weights_only=True)
            if saved.get("metadata") == metadata:
                result[name] = saved["vectors"]
                print(f"Loaded cached vectors: {path}")
                continue

        if encoder is None:
            encoder = load_encoder()

        vectors = get_vectors(
            texts,
            encoder,
            dim=dim,
            batch_size=embedding_config["batch_size"],
            show_progress_bar=True,
        )

        path.parent.mkdir(parents=True, exist_ok=True)
        torch.save({"metadata": metadata, "vectors": vectors}, path)

        result[name] = vectors
        print(f"Saved vectors: {path}")

    return result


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


def make_loaders(
    vectors: dict[str, torch.Tensor],
    targets: dict[str, list[list[int]]],
    batch_size: int = 256,
) -> dict[str, DataLoader]:
    loaders = {}

    for name in SPLIT_NAMES:
        target_tensor = torch.tensor(targets[name], dtype=torch.float32)
        valid_mask = target_tensor.bool().any(dim=-1)

        dataset = TensorDataset(vectors[name][valid_mask], target_tensor[valid_mask])
        loaders[name] = DataLoader(
            dataset, batch_size=batch_size, shuffle=(name == "train")
        )

    return loaders


def run_epoch(
    model: nn.Module,
    loader: DataLoader,
    device: torch.device,
    optimizer: optim.Optimizer | None = None,
    pos_weight: torch.Tensor | None = None,
) -> float:
    is_train = optimizer is not None
    model.train(is_train)

    total_loss = 0.0
    total_count = 0

    with torch.inference_mode(not is_train):
        for inputs, targets in loader:
            count = len(inputs)
            inputs = inputs.to(device)
            targets = targets.to(device)

            logits = model(inputs)
            loss = F.binary_cross_entropy_with_logits(
                logits, targets, pos_weight=pos_weight
            )
            if optimizer is not None:
                optimizer.zero_grad()
                loss.backward()
                optimizer.step()

            total_loss += loss.item() * count
            total_count += count

    return total_loss / total_count


def main():
    config = load_config()
    taxonomy_config = config["taxonomy"]
    train_config = config["train"]
    embedding_config = config["embedding"]
    epochs = train_config["epochs"]
    batch_size = train_config["batch_size"]

    device = torch.device(get_device())
    print(f"Device: {device}")

    target_labels, inputs, targets = load_training_data(
        taxonomy_config["mapping"], taxonomy_config["mapping_version"]
    )
    vectors = load_training_vectors(inputs, embedding_config)
    loaders = make_loaders(vectors, targets, batch_size=batch_size)

    pos_weight_by_train = (
        compute_pos_weight(targets["train"]).to(device)
        if train_config["use_pos_weight"]
        else None
    )

    torch.manual_seed(train_config["seed"])

    model_config = {
        "n_labels": len(target_labels),
        "dim": embedding_config["dim"],
        **config["model"],
    }

    model = Classifier(**model_config).to(device)
    optimizer = optim.AdamW(
        model.parameters(),
        lr=train_config["learning_rate"],
        weight_decay=train_config["weight_decay"],
    )

    best_dev_loss = float("inf")
    checkpoint_path = get_checkpoint_path(config)
    checkpoint_path.parent.mkdir(parents=True, exist_ok=True)

    for epoch in range(1, epochs + 1):
        train_loss = run_epoch(
            model,
            loaders["train"],
            device,
            optimizer=optimizer,
            pos_weight=pos_weight_by_train,
        )
        dev_loss = run_epoch(
            model, loaders["dev"], device, pos_weight=pos_weight_by_train
        )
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
                    "epoch": epoch,
                    "dev_loss": dev_loss,
                },
                checkpoint_path,
            )
            print(f"Saved best model: {checkpoint_path}")


if __name__ == "__main__":
    main()
