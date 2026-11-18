"""Multi-label classification metrics for emotion evaluation."""

import torch


def classification_metrics(
    predicted: torch.Tensor, actual: torch.Tensor, labels: list[str]
) -> dict:
    """Calculate multi-label classification metrics (Micro/Macro Precision, Recall, F1)."""
    if predicted.shape != actual.shape or predicted.shape[1] != len(labels):
        raise ValueError("Prediction and label shapes do not match")

    tp = (predicted & actual).sum(dim=0)
    fp = (predicted & ~actual).sum(dim=0)
    fn = (~predicted & actual).sum(dim=0)
    support = tp + fn
    predicted_count = tp + fp
    denominator = 2 * tp + fp + fn
    f1 = 2 * tp / denominator.clamp(min=1)

    total_tp = tp.sum().item()
    total_predicted = predicted_count.sum().item()
    total_support = support.sum().item()

    per_label = [
        {
            "label": label,
            "support": int(support[i]),
            "predicted": int(predicted_count[i]),
            "precision": (
                tp[i].item() / predicted_count[i].item() if predicted_count[i] else 0.0
            ),
            "recall": tp[i].item() / support[i].item() if support[i] else 0.0,
            "f1": f1[i].item(),
        }
        for i, label in enumerate(labels)
    ]

    return {
        "micro_precision": total_tp / total_predicted if total_predicted else 0.0,
        "micro_recall": total_tp / total_support if total_support else 0.0,
        "micro_f1": (
            2 * total_tp / (total_predicted + total_support)
            if total_predicted + total_support
            else 0.0
        ),
        "macro_precision": sum(item["precision"] for item in per_label) / len(labels),
        "macro_recall": sum(item["recall"] for item in per_label) / len(labels),
        "macro_f1": f1.mean().item(),
        "predicted_labels": int(predicted.sum().item()),
        "predicted_rows": int(predicted.any(dim=1).sum().item()),
        "rows": len(actual),
        "per_label": per_label,
    }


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
