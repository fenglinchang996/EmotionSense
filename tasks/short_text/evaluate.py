"""Evaluate trained short-text emotion classifier on a fixed split.

Usage:
  # Evaluate on test set with default threshold (0.5):
  uv run python -m tasks.short_text.evaluate --mapping family --split test

  # Evaluate on test set with custom threshold (0.35) and sort by F1:
  uv run python -m tasks.short_text.evaluate --mapping family --split test --threshold 0.35 --sort-by f1

  # Evaluate on dev set:
  uv run python -m tasks.short_text.evaluate --mapping family --split dev
"""

import argparse
from pathlib import Path

import torch

from utils import classification_metrics

from .common import MAPPING_NAMES, SPLIT_NAMES
from .predict import load_model
from .train import get_vectors, load_data


def evaluate_split(
    mapping_name: str = "family",
    split_name: str = "test",
    threshold: float = 0.5,
    sort_by: str = "support",
    show_details: bool = True,
) -> dict:
    if split_name not in SPLIT_NAMES:
        raise ValueError(f"Invalid split: {split_name}. Must be one of {SPLIT_NAMES}")

    labels, splits, targets = load_data(mapping_name)
    head, _ = load_model(mapping_name)
    vectors = get_vectors(splits, mapping_name)

    vec = vectors[split_name]
    actual = targets[split_name].bool()

    with torch.inference_mode():
        logits = head(vec)
        probs = logits.sigmoid()
        predicted = probs >= threshold

    metrics = classification_metrics(predicted, actual, labels)

    print(f"\n=================================================================")
    print(
        f" Evaluation: mapping={mapping_name} | split={split_name} | threshold={threshold:.2f}"
    )
    print(f"=================================================================")
    print(f"Total Rows:            {metrics['rows']}")
    print(
        f"Rows with >=1 Pred:    {metrics['predicted_rows']} ({metrics['predicted_rows'] / metrics['rows']:.1%})"
    )
    print(f"Total Predicted Tags:  {metrics['predicted_labels']}")
    print(f"-----------------------------------------------------------------")
    print(
        f"Micro Precision:       {metrics['micro_precision']:.4f} ({metrics['micro_precision']:.2%})"
    )
    print(
        f"Micro Recall:          {metrics['micro_recall']:.4f} ({metrics['micro_recall']:.2%})"
    )
    print(
        f"Micro F1:              {metrics['micro_f1']:.4f} ({metrics['micro_f1']:.2%})"
    )
    print(f"-----------------------------------------------------------------")
    print(
        f"Macro Precision:       {metrics['macro_precision']:.4f} ({metrics['macro_precision']:.2%})"
    )
    print(
        f"Macro Recall:          {metrics['macro_recall']:.4f} ({metrics['macro_recall']:.2%})"
    )
    print(
        f"Macro F1:              {metrics['macro_f1']:.4f} ({metrics['macro_f1']:.2%})"
    )
    print(f"=================================================================")

    if show_details:
        per_label = list(metrics["per_label"])
        if sort_by == "f1":
            per_label.sort(key=lambda x: (x["f1"], x["support"]), reverse=True)
        elif sort_by == "precision":
            per_label.sort(key=lambda x: (x["precision"], x["support"]), reverse=True)
        elif sort_by == "recall":
            per_label.sort(key=lambda x: (x["recall"], x["support"]), reverse=True)
        elif sort_by == "name":
            per_label.sort(key=lambda x: x["label"])
        else:  # support
            per_label.sort(key=lambda x: (x["support"], x["f1"]), reverse=True)

        print(f"\nPer-class Metrics (sorted by {sort_by}):")
        print(
            f"{'Label':<18} | {'Support':>7} | {'Predicted':>9} | {'Precision':>9} | {'Recall':>8} | {'F1':>7}"
        )
        print("-" * 72)
        for row in per_label:
            if row["support"] == 0 and row["predicted"] == 0:
                continue
            print(
                f"{row['label']:<18} | {row['support']:7d} | {row['predicted']:9d} | "
                f"{row['precision']:8.2%} | {row['recall']:7.2%} | {row['f1']:6.2%}"
            )

    return metrics


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument(
        "--mapping",
        choices=MAPPING_NAMES,
        default="family",
        help="Taxonomy mapping scheme (default: family)",
    )
    parser.add_argument(
        "--split",
        choices=list(SPLIT_NAMES),
        default="test",
        help="Split to evaluate (default: test)",
    )
    parser.add_argument(
        "--threshold",
        type=float,
        default=0.5,
        help="Positive prediction probability threshold (default: 0.5)",
    )
    parser.add_argument(
        "--sort-by",
        choices=["support", "f1", "precision", "recall", "name"],
        default="support",
        help="Sort per-class table by column (default: support)",
    )
    parser.add_argument(
        "--no-details",
        action="store_true",
        help="Hide per-class detailed table and show only overall summary",
    )

    args = parser.parse_args()
    evaluate_split(
        mapping_name=args.mapping,
        split_name=args.split,
        threshold=args.threshold,
        sort_by=args.sort_by,
        show_details=not args.no_details,
    )


if __name__ == "__main__":
    main()
