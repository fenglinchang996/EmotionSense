import torch
from torch import nn
from torch.utils.data import DataLoader

from utils import get_device
from utils.metrics import classification_metrics

from .common import load_config
from .model import SequenceClassifier
from .train import (
    ARTIFACTS_DIR,
    SequenceDataset,
    collate_batch,
    load_training_data,
    vector_cache_path,
    vector_metadata,
)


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

    for inputs, targets, valid_mask in loader:
        inputs = inputs.to(device)
        targets = targets.to(device)
        valid_mask = valid_mask.to(device)

        logits = model(inputs, valid_mask)
        scores = logits[valid_mask].sigmoid()
        predicted = scores >= threshold
        actual = targets[valid_mask].bool()

        predictions.append(predicted.cpu())
        actuals.append(actual.cpu())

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
        f"{'label':<12} {'support':>8} {'predicted':>10} "
        f"{'precision':>10} {'recall':>10} {'f1':>10}"
    )
    for item in metrics["per_label"]:
        print(
            f"{item['label']:<12} "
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

    checkpoint_path = ARTIFACTS_DIR / evaluate_config["checkpoint"]
    checkpoint = torch.load(
        checkpoint_path,
        map_location="cpu",
        weights_only=True,
    )
    taxonomy_config = checkpoint["taxonomy_config"]
    target_labels = checkpoint["target_labels"]
    dim = checkpoint["model_config"]["dim"]

    model = SequenceClassifier(**checkpoint["model_config"])
    model.load_state_dict(checkpoint["model_state"])
    model = model.to(device)

    data_labels, _, targets = load_training_data(
        taxonomy_config["mapping"], taxonomy_config["mapping_version"]
    )
    assert data_labels == target_labels, "資料與模型的標籤順序不同"

    cached = torch.load(
        vector_cache_path(split_name),
        map_location="cpu",
        weights_only=True,
    )
    assert cached["metadata"] == vector_metadata(split_name, dim), "向量快取需要更新"

    dataset = SequenceDataset(cached["vectors"], targets[split_name])
    loader = DataLoader(
        dataset,
        batch_size=evaluate_config["batch_size"],
        shuffle=False,
        collate_fn=collate_batch,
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
