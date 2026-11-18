import torch
from torch import nn
from torch.utils.data import DataLoader

from taxonomy.encoding import load_mapping
from utils.device import get_device
from utils.embeddinggemma import get_embed_options, get_encoder_metadata, load_encoder
from utils.metrics import classification_metrics, print_metrics

from .common import get_checkpoint_path, load_config
from .data import load_split, make_loader
from .embedding import build_vectors, get_vector_metadata, load_vectors
from .model import Classifier


@torch.inference_mode()
def evaluate_metrics(
    model: nn.Module,
    loader: DataLoader,
    device: torch.device,
    target_labels: list[str],
    threshold: float = 0.5,
) -> dict:
    model.eval()

    predictions = []
    actuals = []

    for inputs, targets in loader:
        inputs = inputs.to(device)

        scores = model(inputs).sigmoid()
        predicted = scores >= threshold
        actual = targets.bool()

        predictions.append(predicted.cpu())
        actuals.append(actual)

    return classification_metrics(
        torch.cat(predictions, dim=0), torch.cat(actuals, dim=0), target_labels
    )


def main():
    config = load_config()
    evaluate_config = config["evaluate"]
    split_name = evaluate_config["split"]
    threshold = evaluate_config["threshold"]

    device = torch.device(get_device())
    print(f"Device: {device}")

    checkpoint_path = get_checkpoint_path(config)
    print(f"Checkpoint: {checkpoint_path}")
    checkpoint = torch.load(
        checkpoint_path,
        map_location="cpu",
        weights_only=True,
    )
    taxonomy_config = checkpoint["taxonomy_config"]
    target_labels = checkpoint["mapping"]["target_labels"]

    model = Classifier(**checkpoint["model_config"])
    model.load_state_dict(checkpoint["model_state"])
    model = model.to(device)

    mapping, source_to_target = load_mapping(
        taxonomy_config["mapping"], taxonomy_config["mapping_version"]
    )
    if mapping != checkpoint["mapping"]:
        raise ValueError("Mapping does not match the checkpoint snapshot")

    inputs, targets = load_split(split_name, mapping, source_to_target)

    embedding_config = checkpoint["embedding_config"]
    dim = embedding_config["dim"]
    metadata = get_vector_metadata(
        inputs, get_encoder_metadata(), get_embed_options(dim)
    )
    try:
        vectors = load_vectors(split_name, metadata)
    except FileNotFoundError, ValueError:
        encoder = load_encoder()
        vectors = build_vectors(
            split_name,
            inputs,
            encoder,
            metadata,
            dim=dim,
            batch_size=embedding_config["batch_size"],
        )
        del encoder

    loader = make_loader(
        vectors,
        targets,
        batch_size=evaluate_config["batch_size"],
        shuffle=False,
    )

    metrics = evaluate_metrics(
        model,
        loader,
        device,
        target_labels,
        threshold=threshold,
    )

    print(
        f"Mapping: {taxonomy_config['mapping']} {taxonomy_config['mapping_version']} | "
        f"Split: {split_name} | "
        f"Epoch: {checkpoint['epoch']} | "
        f"Threshold: {threshold}"
    )
    print_metrics(metrics)


if __name__ == "__main__":
    main()
