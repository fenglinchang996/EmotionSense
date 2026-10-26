"""Train a multi-label classifier on short-text annotations mapped to GoEmotions.

Run from the project root:
    uv run python train_short_text.py
"""

import argparse
import json
from pathlib import Path

import torch
from sentence_transformers import SentenceTransformer
from torch import nn, optim
from torch.utils.data import DataLoader, TensorDataset

from data.inspect import ANNOTATIONS, GO_MAPPING, TAXONOMY, TAXONOMY_VERSION, read_jsonl
from data.split import SPLIT_NAMES, make_splits
from goemotions.experiment import classification_metrics
from taxonomy.encoding import check_mapping, map_labels, multi_hot

MODEL_ID = "google/embeddinggemma-2"
DIM = 768
CACHE_PATH = Path("artifacts/short_text_vectors.pt")
CLASSIFIER_PATH = Path("artifacts/short_text_classifier.pt")


def load_data():
    """Load short-text.jsonl, filter rows mappable to GoEmotions, and create splits."""
    rows = read_jsonl(ANNOTATIONS)
    taxonomy = read_jsonl(TAXONOMY)
    mapping = json.loads(GO_MAPPING.read_text(encoding="utf-8"))
    source_to_target = check_mapping(
        mapping,
        [item["id"] for item in taxonomy],
        TAXONOMY_VERSION,
        "go",
        "v1",
        GO_MAPPING,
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
    encoder = SentenceTransformer(
        MODEL_ID,
        device="mps",
        config_kwargs={"vision_config": None, "audio_config": None},
        model_kwargs={"dtype": torch.float32},
    )
    print(f"Device: {encoder.device}")
    print(f"dtype: {encoder.dtype}")
    print(
        "Total number of parameters in the model:",
        sum([p.numel() for _, p in encoder.named_parameters()]),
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


def get_vectors(splits: dict[str, list[dict]]) -> dict[str, torch.Tensor]:
    """Load cached embeddings if available; otherwise compute and save them."""
    if CACHE_PATH.exists():
        print(f"Loaded cached embeddings from {CACHE_PATH}")
        return torch.load(CACHE_PATH, weights_only=True)

    encoder = load_encoder()
    vectors = {
        name: embed([row["text"] for row in splits[name]], encoder)
        for name in SPLIT_NAMES
    }
    CACHE_PATH.parent.mkdir(parents=True, exist_ok=True)
    torch.save(vectors, CACHE_PATH)
    print(f"Saved embeddings cache to {CACHE_PATH}")
    return vectors


def classifier(n_labels: int) -> nn.Module:
    return nn.Sequential(
        nn.LayerNorm(DIM),
        nn.Linear(DIM, 64),
        nn.ReLU(),
        nn.Linear(64, n_labels),
    )


def train(train_x: torch.Tensor, train_y: torch.Tensor, n_labels: int) -> nn.Module:
    EPOCHS = 100
    torch.manual_seed(42)
    dataloader = DataLoader(
        TensorDataset(train_x, train_y), batch_size=256, shuffle=True
    )
    head = classifier(n_labels)
    optimizer = optim.AdamW(head.parameters(), lr=0.001)
    criteria = nn.BCEWithLogitsLoss()
    for epoch in range(EPOCHS):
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
        print(f"epoch {epoch + 1} loss: {avg_loss}")
    torch.save(head.state_dict(), CLASSIFIER_PATH)
    return head


def run_train(force=False):
    labels, splits, targets = load_data()
    n_labels = len(labels)
    vectors = get_vectors(splits)
    if CLASSIFIER_PATH.exists() and not force:
        head = classifier(n_labels)
        head.load_state_dict(torch.load(CLASSIFIER_PATH, weights_only=True))
    else:
        head = train(vectors["train"], targets["train"], n_labels)
    head.eval()

    with torch.inference_mode():
        predicted = head(vectors["test"]).sigmoid() >= 0.5
        metrics = classification_metrics(predicted, targets["test"].bool(), labels)
        print(f"Micro Precision: {metrics["micro_precision"]}")
        print(f"Micro Recall:    {metrics["micro_recall"]}")
        print(f"Macro Precision: {metrics["macro_precision"]}")
        print(f"Macro Recall:    {metrics["macro_recall"]}")


def predict():
    labels, _, _ = load_data()
    head = classifier(len(labels))
    head.load_state_dict(torch.load(CLASSIFIER_PATH, weights_only=True))
    head.eval()
    encoder = load_encoder()
    while True:
        text = input("Enter text(or 'q' to quit): ").strip()
        if text == "q":
            break
        vec = embed([text], encoder)
        with torch.inference_mode():
            scores = head(vec).sigmoid()[0]
            for idx in scores.argsort(descending=True)[:3].tolist():
                print(f"{labels[idx]}: {scores[idx].item():.3f}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("train")
    sub.add_parser("predict")
    args = parser.parse_args()
    if args.command == "train":
        run_train(True)
    elif args.command == "predict":
        predict()


if __name__ == "__main__":
    main()
