import torch
import torch.nn.functional as F
from torch import nn, optim
from torch.utils.data import DataLoader

from tasks.short_text.common import (
    SPLITS_DIR,
    get_checkpoint_path,
    load_config,
    load_mapping,
)
from tasks.short_text.data import load_split, make_loader
from tasks.short_text.embedding import (
    build_vectors,
    get_vector_metadata,
    load_vectors,
)
from utils.device import get_device
from utils.embeddinggemma import get_embed_options, get_encoder_metadata, load_encoder
from utils.training import compute_pos_weight, get_data_metadata

from .model import Classifier

TRAIN_SPLIT_NAMES = ("train", "dev")


def load_training_data(mapping_name: str, mapping_version: str):
    mapping, source_to_target = load_mapping(mapping_name, mapping_version)

    inputs = {}
    targets = {}

    for name in TRAIN_SPLIT_NAMES:
        inputs[name], targets[name] = load_split(name, mapping, source_to_target)

    return mapping, inputs, targets


def training_metadata() -> dict:
    split_paths = {
        name: SPLITS_DIR / f"short-text.{name}.jsonl" for name in TRAIN_SPLIT_NAMES
    }
    return get_data_metadata(split_paths)


def load_training_vectors(
    inputs: dict[str, list[str]], embedding_config: dict
) -> dict[str, torch.Tensor]:
    result = {}
    encoder = None
    dim = embedding_config["dim"]
    encoder_metadata = get_encoder_metadata()
    embed_options = get_embed_options(dim)

    for name, texts in inputs.items():
        metadata = get_vector_metadata(texts, encoder_metadata, embed_options)
        try:
            result[name] = load_vectors(name, metadata)
        except FileNotFoundError, ValueError:
            if encoder is None:
                encoder = load_encoder()
            result[name] = build_vectors(
                name,
                texts,
                encoder,
                metadata,
                dim=dim,
                batch_size=embedding_config["batch_size"],
            )

    return result


def make_loaders(
    vectors: dict[str, torch.Tensor],
    targets: dict[str, list[list[int]]],
    batch_size: int = 256,
) -> dict[str, DataLoader]:
    loaders = {}

    for name in TRAIN_SPLIT_NAMES:
        loaders[name] = make_loader(
            vectors[name],
            targets[name],
            batch_size=batch_size,
            shuffle=(name == "train"),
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

    data_metadata = training_metadata()

    mapping, inputs, targets = load_training_data(
        taxonomy_config["mapping"], taxonomy_config["mapping_version"]
    )
    target_labels = mapping["target_labels"]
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
                    "mapping": mapping,
                    "data_metadata": data_metadata,
                    "epoch": epoch,
                    "dev_loss": dev_loss,
                },
                checkpoint_path,
            )
            print(f"Saved best model: {checkpoint_path}")


if __name__ == "__main__":
    main()
