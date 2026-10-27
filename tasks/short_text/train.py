"""Train a multi-label classifier on short-text annotations.

Run from the project root:
    uv run python -m tasks.short_text.train train --mapping family
    uv run python -m tasks.short_text.train predict --mapping family
"""

import argparse
import json
from pathlib import Path

import torch
from sentence_transformers import SentenceTransformer
from torch import nn, optim
from torch.utils.data import DataLoader, TensorDataset

from goemotions.experiment import classification_metrics
from taxonomy.encoding import check_mapping, map_labels, multi_hot

from .inspect import (
    ANNOTATIONS,
    FAMILY_MAPPING,
    GO_MAPPING,
    ROOT,
    TAXONOMY,
    TAXONOMY_VERSION,
    read_jsonl,
)
from .split import SPLIT_NAMES, make_splits

MODEL_ID = "google/embeddinggemma-2"
DIM = 768
ARTIFACTS_DIR = ROOT / "artifacts"


def get_device() -> str:
    if torch.cuda.is_available():
        return "cuda"
    if torch.backends.mps.is_available():
        return "mps"
    return "cpu"


def get_mapping_info(mapping_name: str) -> tuple[Path, str]:
    if mapping_name == "family":
        return FAMILY_MAPPING, "family"
    if mapping_name == "go":
        return GO_MAPPING, "go"
    raise ValueError(f"Unsupported mapping: {mapping_name}")


def get_cache_path(mapping_name: str) -> Path:
    return ARTIFACTS_DIR / f"short_text_{mapping_name}_vectors.pt"


def get_classifier_path(mapping_name: str) -> Path:
    return ARTIFACTS_DIR / f"short_text_{mapping_name}_classifier.pt"


def load_data(mapping_name: str = "family"):
    """Load dataset.jsonl, filter rows mappable to target taxonomy, and create splits."""
    if not ANNOTATIONS.exists():
        raise FileNotFoundError(
            f"Annotations file not found: {ANNOTATIONS}. Run merge.py first."
        )
    rows = read_jsonl(ANNOTATIONS)
    taxonomy = read_jsonl(TAXONOMY)
    mapping_path, target_scheme = get_mapping_info(mapping_name)
    mapping = json.loads(mapping_path.read_text(encoding="utf-8"))
    source_to_target = check_mapping(
        mapping,
        [item["id"] for item in taxonomy],
        TAXONOMY_VERSION,
        target_scheme,
        "v1",
        mapping_path,
    )
    labels: list[str] = mapping["target_labels"]

    mappable = [row for row in rows if set(row["labels"]).issubset(source_to_target)]
    splits = make_splits(mappable)
    targets = {
        name: torch.tensor(
            [
                multi_hot(map_labels(r["labels"], source_to_target), labels)
                for r in splits[name]
            ],
            dtype=torch.float32,
        )
        for name in SPLIT_NAMES
    }
    return labels, splits, targets


def load_encoder() -> SentenceTransformer:
    device = get_device()
    encoder = SentenceTransformer(
        MODEL_ID,
        device=device,
        config_kwargs={"vision_config": None, "audio_config": None},
        model_kwargs={"dtype": torch.float32},
    )
    print(f"Device: {encoder.device}")
    print(f"dtype: {encoder.dtype}")
    print(
        "Total number of parameters in the model:",
        sum(p.numel() for p in encoder.parameters()),
    )
    return encoder


def embed(texts: list[str], encoder: SentenceTransformer) -> torch.Tensor:
    return encoder.encode(
        texts,
        prompt="task: classification | query: ",
        batch_size=64,
        truncate_dim=DIM,
        normalize_embeddings=True,
        convert_to_tensor=True,
        show_progress_bar=False,
    ).to("cpu")


def get_vectors(splits: dict[str, list[dict]], mapping_name: str) -> dict[str, torch.Tensor]:
    """Load cached embeddings if available; otherwise compute and save them."""
    cache_path = get_cache_path(mapping_name)
    if cache_path.exists():
        print(f"Loaded cached embeddings from {cache_path}")
        return torch.load(cache_path, weights_only=True)

    encoder = load_encoder()
    vectors = {
        name: embed([row["text"] for row in splits[name]], encoder)
        for name in SPLIT_NAMES
    }
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    torch.save(vectors, cache_path)
    print(f"Saved embeddings cache to {cache_path}")
    return vectors


def classifier(n_labels: int) -> nn.Module:
    return nn.Sequential(
        nn.LayerNorm(DIM),
        nn.Linear(DIM, 64),
        nn.ReLU(),
        nn.Linear(64, n_labels),
    )


def train(train_x: torch.Tensor, train_y: torch.Tensor, n_labels: int, checkpoint_path: Path) -> nn.Module:
    epochs = 100
    torch.manual_seed(42)
    dataloader = DataLoader(
        TensorDataset(train_x, train_y), batch_size=256, shuffle=True
    )
    head = classifier(n_labels)
    optimizer = optim.AdamW(head.parameters(), lr=0.001)
    criteria = nn.BCEWithLogitsLoss()
    for epoch in range(epochs):
        head.train()
        running_loss = 0.0
        for batch_x, batch_y in dataloader:
            optimizer.zero_grad()
            logits = head(batch_x)
            loss = criteria(logits, batch_y)
            loss.backward()
            optimizer.step()
            running_loss += loss.item()
        avg_loss = running_loss / len(dataloader)
        print(f"epoch {epoch + 1} loss: {avg_loss:.4f}")
    checkpoint_path.parent.mkdir(parents=True, exist_ok=True)
    torch.save(head.state_dict(), checkpoint_path)
    print(f"Saved classifier checkpoint to {checkpoint_path}")
    return head


def run_train(mapping_name: str = "family", force: bool = False) -> None:
    labels, splits, targets = load_data(mapping_name)
    n_labels = len(labels)
    vectors = get_vectors(splits, mapping_name)
    classifier_path = get_classifier_path(mapping_name)

    if classifier_path.exists() and not force:
        print(f"Loaded existing checkpoint from {classifier_path}")
        head = classifier(n_labels)
        head.load_state_dict(torch.load(classifier_path, weights_only=True))
    else:
        head = train(vectors["train"], targets["train"], n_labels, classifier_path)
    head.eval()

    with torch.inference_mode():
        predicted = head(vectors["test"]).sigmoid() >= 0.5
        metrics = classification_metrics(predicted, targets["test"].bool(), labels)
        print(f"Micro Precision: {metrics['micro_precision']:.4f}")
        print(f"Micro Recall:    {metrics['micro_recall']:.4f}")
        print(f"Macro Precision: {metrics['macro_precision']:.4f}")
        print(f"Macro Recall:    {metrics['macro_recall']:.4f}")


def predict(mapping_name: str = "family") -> None:
    labels, _, _ = load_data(mapping_name)
    classifier_path = get_classifier_path(mapping_name)
    if not classifier_path.exists():
        raise FileNotFoundError(
            f"Classifier checkpoint not found: {classifier_path}. Run training first."
        )

    head = classifier(len(labels))
    head.load_state_dict(torch.load(classifier_path, weights_only=True))
    head.eval()
    encoder = load_encoder()

    while True:
        text = input("Enter text (or 'q' to quit): ").strip()
        if text == "q":
            break
        vec = embed([text], encoder)
        with torch.inference_mode():
            scores = head(vec).sigmoid()[0]
            for idx in scores.argsort(descending=True)[:5].tolist():
                print(f"{labels[idx]}: {scores[idx].item():.3f}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    train_parser = sub.add_parser("train", help="Train short-text classification head")
    train_parser.add_argument(
        "--mapping",
        choices=["family", "go"],
        default="family",
        help="Target taxonomy mapping scheme (default: family)",
    )
    train_parser.add_argument(
        "--force",
        action="store_true",
        help="Retrain classifier even if checkpoint exists",
    )

    predict_parser = sub.add_parser("predict", help="Interactive prediction CLI")
    predict_parser.add_argument(
        "--mapping",
        choices=["family", "go"],
        default="family",
        help="Target taxonomy mapping scheme (default: family)",
    )

    args = parser.parse_args()
    if args.command == "train":
        run_train(args.mapping, args.force)
    elif args.command == "predict":
        predict(args.mapping)


if __name__ == "__main__":
    main()
