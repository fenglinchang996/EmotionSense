import argparse
import json
from pathlib import Path

import torch
import torch.nn.functional as F
from torch import nn, optim
from torch.utils.data import DataLoader

from utils.device import get_device
from utils.embeddinggemma import get_embed_options, get_encoder_metadata, load_encoder
from utils.training import compute_pos_weight, get_data_metadata

from .common import (
    create_model_dir,
    get_annotations_dir,
    get_artifacts_dir,
    load_config,
    load_mapping,
)
from .data import build_speakers, get_indices, load_split, make_loader
from .embedding import build_vectors, get_vector_metadata, load_vectors
from .model import build_model

TRAIN_SPLIT_NAMES = ("train", "dev")


def load_training_data(splits_dir: Path, mapping_name: str, mapping_version: str):
    mapping, source_to_target = load_mapping(mapping_name, mapping_version)

    splits = {}
    targets = {}

    for name in TRAIN_SPLIT_NAMES:
        splits[name], targets[name] = load_split(
            splits_dir, name, mapping, source_to_target
        )

    return mapping, splits, targets


def training_metadata(splits_dir: Path, datasets: list[str]) -> dict:
    split_paths = {
        name: splits_dir / f"long-text.{name}.jsonl" for name in TRAIN_SPLIT_NAMES
    }
    return {"datasets": datasets, **get_data_metadata(split_paths)}


def load_training_vectors(
    vectors_dir: Path, splits: dict[str, list[dict]], embedding_config: dict
) -> dict[str, list[torch.Tensor]]:
    result = {}
    encoder = None
    dim = embedding_config["dim"]
    encoder_metadata = get_encoder_metadata()
    embed_options = get_embed_options(dim)

    for name, rows in splits.items():
        metadata = get_vector_metadata(rows, encoder_metadata, embed_options)
        try:
            result[name] = load_vectors(vectors_dir, name, metadata)
        except FileNotFoundError, ValueError:
            if encoder is None:
                encoder = load_encoder()
            result[name] = build_vectors(
                vectors_dir,
                name,
                rows,
                encoder,
                metadata,
                dim=dim,
                batch_size=embedding_config["batch_size"],
            )

    return result


def make_loaders(vectors, targets, speakers, batch_size: int = 32):
    loaders = {}

    for name in TRAIN_SPLIT_NAMES:
        loaders[name] = make_loader(
            vectors[name],
            targets[name],
            speakers[name],
            batch_size=batch_size,
            shuffle=(name == "train"),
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

    for inputs, targets, speakers, input_mask, target_mask in loader:
        unit_count = target_mask.sum().item()
        if unit_count == 0:
            continue

        inputs = inputs.to(device)
        targets = targets.to(device)
        speakers = speakers.to(device)
        input_mask = input_mask.to(device)
        target_mask = target_mask.to(device)

        optimizer.zero_grad()

        logits = model(inputs, input_mask, speakers=speakers)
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

    for inputs, targets, speakers, input_mask, target_mask in loader:
        unit_count = target_mask.sum().item()
        if unit_count == 0:
            continue

        inputs = inputs.to(device)
        targets = targets.to(device)
        speakers = speakers.to(device)
        input_mask = input_mask.to(device)
        target_mask = target_mask.to(device)

        logits = model(inputs, input_mask, speakers=speakers)
        loss = compute_loss(logits, targets, target_mask, pos_weight=pos_weight)

        total_loss += loss.item() * unit_count
        total_units += unit_count

    if total_units == 0:
        raise ValueError("驗證資料沒有可用的映射答案")

    return total_loss / total_units


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("article", "dialogue"))
    args = parser.parse_args()

    config = load_config(args.mode)

    splits_dir = get_annotations_dir(args.mode) / "splits"
    artifacts_dir = get_artifacts_dir(args.mode)

    taxonomy_config = config["taxonomy"]
    train_config = config["train"]
    embedding_config = config["embedding"]
    epochs = train_config["epochs"]
    batch_size = train_config["batch_size"]

    device = torch.device(get_device())
    print(f"Device: {device}")

    data_metadata = training_metadata(splits_dir, config["data"]["datasets"])
    mapping, splits, targets = load_training_data(
        splits_dir, taxonomy_config["mapping"], taxonomy_config["mapping_version"]
    )
    target_labels = mapping["target_labels"]
    vectors = load_training_vectors(artifacts_dir / "vectors", splits, embedding_config)
    data_metadata["sample_rates"] = config["data"].get("sample_rates", {})
    for name in TRAIN_SPLIT_NAMES:
        indices = get_indices(splits[name], sample_rates=data_metadata["sample_rates"], seed=train_config["seed"])
        splits[name] = [splits[name][i] for i in indices]
        targets[name] = [targets[name][i] for i in indices]
        vectors[name] = [vectors[name][i] for i in indices]
    pos_weight = (
        compute_pos_weight(
            [target for sequence in targets["train"] for target in sequence]
        ).to(device)
        if train_config["use_pos_weight"]
        else None
    )
    speakers = {name: build_speakers(rows) for name, rows in splits.items()}
    loaders = make_loaders(vectors, targets, speakers, batch_size=batch_size)

    torch.manual_seed(train_config["seed"])

    model_config = {
        "n_labels": len(target_labels),
        "dim": embedding_config["dim"],
        **config["model"],
    }

    model_type = config["model_type"]
    model = build_model(model_type, model_config).to(device)

    optimizer = optim.AdamW(
        model.parameters(),
        lr=train_config["learning_rate"],
        weight_decay=train_config["weight_decay"],
    )

    best_dev_loss = float("inf")
    model_dir = create_model_dir(artifacts_dir / "models")
    checkpoint_path = model_dir / "checkpoint.pt"
    history = []

    for epoch in range(1, epochs + 1):
        train_loss = train_one_epoch(
            model, loaders["train"], optimizer, device, pos_weight=pos_weight
        )
        dev_loss = evaluate_loss(model, loaders["dev"], device, pos_weight=pos_weight)

        history.append(
            {
                "epoch": epoch,
                "train_loss": train_loss,
                "dev_loss": dev_loss,
            }
        )
        (model_dir / "history.json").write_text(
            json.dumps(history, indent=2) + "\n",
            encoding="utf-8",
        )

        print(
            f"Epoch {epoch:02d}/{epochs} "
            f"train_loss={train_loss:.4f} "
            f"dev_loss={dev_loss:.4f}"
        )

        if dev_loss < best_dev_loss:
            best_dev_loss = dev_loss

            metadata = {
                "model_type": model_type,
                "epoch": epoch,
                "dev_loss": dev_loss,
                "model_config": model_config,
                "train_config": train_config,
                "embedding_config": embedding_config,
                "taxonomy_config": taxonomy_config,
                "mapping": mapping,
                "data_metadata": data_metadata,
            }

            torch.save(
                {
                    **metadata,
                    "model_state": model.state_dict(),
                },
                checkpoint_path,
            )
            (model_dir / "metadata.json").write_text(
                json.dumps(metadata, ensure_ascii=False, indent=2) + "\n",
                encoding="utf-8",
            )
            print(f"Saved best model: {checkpoint_path}")


if __name__ == "__main__":
    main()
