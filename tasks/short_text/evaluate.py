import torch
from torch import nn
from torch.utils.data import DataLoader

from tasks.short_text.common import get_checkpoint_path, load_config
from tasks.short_text.model import Classifier
from tasks.short_text.train import (
    load_training_data,
    load_training_vectors,
    make_loaders,
)
from utils import classification_metrics
from utils.device import get_device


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


def print_metrics(metrics: dict):
    for average in ("micro", "macro"):
        print(
            f"{average:5} "
            f"precision={metrics[f'{average}_precision']:.4f} "
            f"recall={metrics[f'{average}_recall']:.4f} "
            f"f1={metrics[f'{average}_f1']:.4f}"
        )
    print()
    print(
        f"{'label':<16} {'support':>8} {'predicted':>10} "
        f"{'precision':>10} {'recall':>10} {'f1':>10}"
    )
    for item in metrics["per_label"]:
        print(
            f"{item['label']:<16} "
            f"{item['support']:>8} "
            f"{item['predicted']:>10} "
            f"{item['precision']:>10.4f} "
            f"{item['recall']:>10.4f} "
            f"{item['f1']:>10.4f}"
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
    target_labels = checkpoint["target_labels"]

    model = Classifier(**checkpoint["model_config"])
    model.load_state_dict(checkpoint["model_state"])
    model = model.to(device)

    data_labels, inputs, targets = load_training_data(
        taxonomy_config["mapping"], taxonomy_config["mapping_version"]
    )
    assert (
        data_labels == target_labels
    ), "Data labels and target labels are not the same"

    vectors = load_training_vectors(inputs, checkpoint["embedding_config"])
    loaders = make_loaders(vectors, targets, batch_size=evaluate_config["batch_size"])

    metrics = evaluate_metrics(
        model,
        loaders[split_name],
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
