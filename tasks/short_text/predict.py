"""Inference CLI for short-text multi-label emotion classification.

Usage:
  # Predict a single text:
  uv run python -m tasks.short_text.predict --text "這部電影真的太好看了！"

  # Interactive mode:
  uv run python -m tasks.short_text.predict --mapping family

  # Predict with GoEmotions 28-class mapping:
  uv run python -m tasks.short_text.predict --mapping go --text "I am so grateful for your help!"
"""

import argparse
from pathlib import Path

import torch
from sentence_transformers import SentenceTransformer

from .common import MAPPING_NAMES, get_mapping_info
from .train import (
    DIM,
    MODEL_ID,
    MODEL_REVISION,
    PROMPT,
    classifier,
    embed,
    get_classifier_path,
    load_encoder,
)


def load_model(
    mapping_name: str = "family",
    checkpoint_path: Path | None = None,
) -> tuple[torch.nn.Module, list[str]]:
    """Load trained classifier and its target labels."""
    path = checkpoint_path or get_classifier_path(mapping_name)
    if not path.exists():
        raise FileNotFoundError(
            f"Classifier checkpoint not found: {path}. Run training first:\n"
            f"  uv run python -m tasks.short_text.train --mapping {mapping_name}"
        )

    ckpt = torch.load(path, map_location="cpu", weights_only=True)
    if not isinstance(ckpt, dict) or not {"metadata", "labels", "state_dict"} <= set(ckpt):
        raise ValueError(f"Checkpoint lacks input metadata; retrain it with the current train.py: {path}")
    if ckpt.get("mapping") != mapping_name:
        raise ValueError(f"Checkpoint mapping does not match --mapping {mapping_name}: {path}")
    mapping_path, _ = get_mapping_info(mapping_name)
    if ckpt["metadata"].get("mapping_mtime_ns") != mapping_path.stat().st_mtime_ns:
        raise ValueError(f"Mapping changed since checkpoint training; rerun train.py: {path}")
    encoder_metadata = ckpt["metadata"].get("encoder", {})
    if any((
        encoder_metadata.get("model_id") != MODEL_ID,
        encoder_metadata.get("model_revision") != MODEL_REVISION,
        encoder_metadata.get("prompt") != PROMPT,
        encoder_metadata.get("dim") != DIM,
    )):
        raise ValueError(f"Checkpoint encoder settings do not match inference: {path}")
    labels = ckpt["labels"]

    head = classifier(len(labels))
    head.load_state_dict(ckpt["state_dict"])
    head.eval()
    return head, labels


def predict(
    text: str,
    encoder: SentenceTransformer,
    head: torch.nn.Module,
    labels: list[str],
) -> list[tuple[str, float]]:
    vec = embed([text], encoder)

    with torch.inference_mode():
        scores = head(vec).sigmoid()[0]

    ranked_indices = scores.argsort(descending=True).tolist()
    return [(labels[idx], scores[idx].item()) for idx in ranked_indices]


def display_predictions(
    text: str,
    predictions: list[tuple[str, float]],
    top_k: int = 5,
    threshold: float = 0.5,
) -> None:
    print(f'\nText: "{text}"')
    print(f"Top {top_k} predictions (threshold >= {threshold}):")
    for label, prob in predictions[:top_k]:
        mark = "★" if prob >= threshold else " "
        bar = "█" * int(prob * 20)
        print(f"  {mark} {label:<16} {prob:6.2%} {bar}")


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--text", type=str, help="Single text input to classify")
    parser.add_argument(
        "--mapping",
        choices=MAPPING_NAMES,
        default="family",
        help="Taxonomy mapping scheme (default: family)",
    )
    parser.add_argument(
        "--top-k",
        type=int,
        default=5,
        help="Number of top predictions to show (default: 5)",
    )
    parser.add_argument(
        "--threshold",
        type=float,
        default=0.5,
        help="Positive detection threshold (default: 0.5)",
    )
    parser.add_argument("--checkpoint", type=Path, help="Custom checkpoint path (.pt)")

    args = parser.parse_args()

    print(f"Loading {args.mapping} classifier...")
    head, labels = load_model(args.mapping, args.checkpoint)
    print("Loading text encoder...")
    encoder = load_encoder()

    if args.text:
        preds = predict(args.text, encoder, head, labels)
        display_predictions(
            args.text, preds, top_k=args.top_k, threshold=args.threshold
        )
    else:
        print("\n--- Interactive Emotion Prediction ---")
        print("Type any sentence to classify (or 'q' to quit):")
        while True:
            try:
                line = input("\n> ").strip()
            except (KeyboardInterrupt, EOFError):
                break
            if not line or line.lower() == "q":
                break
            preds = predict(line, encoder, head, labels)
            display_predictions(line, preds, top_k=args.top_k, threshold=args.threshold)


if __name__ == "__main__":
    main()
