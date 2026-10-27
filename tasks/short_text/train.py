"""Train a multi-label classifier on fixed short-text train/dev/test files.

Run from the project root:
    uv run python -m tasks.short_text.train --mapping family
    uv run python -m tasks.short_text.train --mapping go --force
"""

import argparse
import json
from pathlib import Path

import sentence_transformers
import torch
from sentence_transformers import SentenceTransformer
from torch import nn, optim
from torch.utils.data import DataLoader, TensorDataset

from taxonomy.encoding import check_mapping, map_labels, multi_hot
from utils import classification_metrics, get_device
from utils.embeddinggemma import CLASSIFICATION_PROMPT, MODEL_ID, MODEL_REVISION

from .inspect import (
    ANNOTATIONS,
    FAMILY_MAPPING,
    GO_MAPPING,
    ROOT,
    TAXONOMY,
    TAXONOMY_VERSION,
    read_jsonl,
)

PROMPT = CLASSIFICATION_PROMPT
DIM = 768
EPOCHS = 100
LEARNING_RATE = 0.001
ARTIFACTS_DIR = ROOT / "artifacts"
SPLIT_NAMES = ("train", "dev", "test")
SPLITS_DIR = ANNOTATIONS.parent / "splits"
SPLIT_PATHS = {name: SPLITS_DIR / f"short-text.{name}.jsonl" for name in SPLIT_NAMES}


def get_mapping_info(mapping_name: str) -> tuple[Path, str]:
    if mapping_name == "family":
        return FAMILY_MAPPING, "family"
    if mapping_name == "go":
        return GO_MAPPING, "go"
    raise ValueError(f"Unsupported mapping: {mapping_name}")


def get_cache_path(mapping_name: str, split_name: str) -> Path:
    return ARTIFACTS_DIR / f"short_text_{mapping_name}_{split_name}_vectors.pt"


def get_classifier_path(mapping_name: str) -> Path:
    return ARTIFACTS_DIR / f"short_text_{mapping_name}_classifier.pt"


def load_data(mapping_name: str = "family"):
    """Load and map the three completed split files without assigning splits."""
    missing = [path for path in SPLIT_PATHS.values() if not path.is_file()]
    if missing:
        raise FileNotFoundError(
            f"Missing split files: {', '.join(map(str, missing))}. Run split.py first."
        )
    source_splits = {name: read_jsonl(SPLIT_PATHS[name]) for name in SPLIT_NAMES}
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

    splits = {
        name: [
            row
            for row in source_splits[name]
            if set(row["labels"]).issubset(source_to_target)
        ]
        for name in SPLIT_NAMES
    }
    for name in SPLIT_NAMES:
        excluded = len(source_splits[name]) - len(splits[name])
        if excluded:
            print(
                f"{name}: excluded {excluded} records without a {mapping_name} mapping"
            )
        if not splits[name]:
            raise ValueError(f"No mappable records in {SPLIT_PATHS[name]}")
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
        revision=MODEL_REVISION,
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
        prompt=PROMPT,
        batch_size=64,
        truncate_dim=DIM,
        normalize_embeddings=True,
        convert_to_tensor=True,
        show_progress_bar=False,
    ).to("cpu")


def encoder_metadata() -> dict:
    return {
        "model_id": MODEL_ID,
        "model_revision": MODEL_REVISION,
        "sentence_transformers_version": sentence_transformers.__version__,
        "prompt": PROMPT,
        "dim": DIM,
        "dtype": "float32",
        "normalize_embeddings": True,
    }


def vector_metadata(split_name: str, mapping_path: Path) -> dict:
    return {
        "split_mtime_ns": SPLIT_PATHS[split_name].stat().st_mtime_ns,
        "mapping_mtime_ns": mapping_path.stat().st_mtime_ns,
        "encoder": encoder_metadata(),
    }


def get_vectors(
    splits: dict[str, list[dict]], mapping_name: str, force: bool = False
) -> dict[str, torch.Tensor]:
    """Reuse vectors while the split file and encoder settings are unchanged."""
    vectors = {}
    missing = {}
    mapping_path, _ = get_mapping_info(mapping_name)
    for name in SPLIT_NAMES:
        path = get_cache_path(mapping_name, name)
        metadata = vector_metadata(name, mapping_path)
        if path.exists() and not force:
            saved = torch.load(path, map_location="cpu", weights_only=True)
            cached = saved.get("vectors") if isinstance(saved, dict) else None
            if (
                isinstance(saved, dict)
                and saved.get("metadata") == metadata
                and isinstance(cached, torch.Tensor)
                and cached.shape == (len(splits[name]), DIM)
                and cached.dtype == torch.float32
                and torch.isfinite(cached).all()
            ):
                vectors[name] = cached
                print(f"Loaded cached embeddings from {path}")
                continue
        missing[name] = (path, metadata)

    if missing:
        encoder = load_encoder()
        for name, (path, metadata) in missing.items():
            vectors[name] = embed([row["text"] for row in splits[name]], encoder)
            path.parent.mkdir(parents=True, exist_ok=True)
            torch.save({"metadata": metadata, "vectors": vectors[name]}, path)
            print(f"Saved embeddings cache to {path}")
    return vectors


def classifier_metadata(labels: list[str], mapping_path: Path) -> dict:
    return {
        "schema_version": 1,
        "train_mtime_ns": SPLIT_PATHS["train"].stat().st_mtime_ns,
        "mapping_mtime_ns": mapping_path.stat().st_mtime_ns,
        "labels": labels,
        "encoder": encoder_metadata(),
        "architecture": [DIM, 64, len(labels)],
        "optimizer": "AdamW",
        "loss": "BCEWithLogitsLoss",
        "batch_size": 256,
        "epochs": EPOCHS,
        "learning_rate": LEARNING_RATE,
        "seed": 42,
    }


def classifier(n_labels: int) -> nn.Module:
    return nn.Sequential(
        nn.LayerNorm(DIM),
        nn.Linear(DIM, 64),
        nn.ReLU(),
        nn.Linear(64, n_labels),
    )


def train(
    train_x: torch.Tensor,
    train_y: torch.Tensor,
    labels: list[str],
    checkpoint_path: Path,
    mapping_name: str,
    metadata: dict,
) -> nn.Module:
    n_labels = len(labels)
    torch.manual_seed(42)
    dataloader = DataLoader(
        TensorDataset(train_x, train_y), batch_size=256, shuffle=True
    )
    head = classifier(n_labels)
    optimizer = optim.AdamW(head.parameters(), lr=LEARNING_RATE)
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
        print(f"epoch {epoch + 1} loss: {avg_loss:.4f}")
    checkpoint_path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "state_dict": head.state_dict(),
        "labels": labels,
        "mapping": mapping_name,
        "dim": DIM,
        "metadata": metadata,
    }
    torch.save(payload, checkpoint_path)
    print(f"Saved classifier checkpoint to {checkpoint_path}")
    return head


def run_train(mapping_name: str = "family", force: bool = False) -> None:
    labels, splits, targets = load_data(mapping_name)
    n_labels = len(labels)
    vectors = get_vectors(splits, mapping_name, force=force)
    classifier_path = get_classifier_path(mapping_name)
    mapping_path, _ = get_mapping_info(mapping_name)
    metadata = classifier_metadata(labels, mapping_path)

    head = None
    if classifier_path.exists() and not force:
        ckpt = torch.load(classifier_path, map_location="cpu", weights_only=True)
        if isinstance(ckpt, dict) and ckpt.get("metadata") == metadata:
            head = classifier(n_labels)
            head.load_state_dict(ckpt["state_dict"])
            print(f"Loaded existing checkpoint from {classifier_path}")
        else:
            print(f"Checkpoint inputs changed; retraining {classifier_path}")
    if head is None:
        head = train(
            vectors["train"],
            targets["train"],
            labels,
            classifier_path,
            mapping_name,
            metadata,
        )
    head.eval()

    with torch.inference_mode():
        predicted = head(vectors["test"]).sigmoid() >= 0.5
        metrics = classification_metrics(predicted, targets["test"].bool(), labels)
        print(f"Micro Precision: {metrics['micro_precision']:.4f}")
        print(f"Micro Recall:    {metrics['micro_recall']:.4f}")
        print(f"Macro Precision: {metrics['macro_precision']:.4f}")
        print(f"Macro Recall:    {metrics['macro_recall']:.4f}")


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument(
        "--mapping",
        choices=["family", "go"],
        default="family",
        help="Target taxonomy mapping scheme (default: family)",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Recompute embeddings and retrain even if matching artifacts exist",
    )

    args = parser.parse_args()
    run_train(args.mapping, args.force)


if __name__ == "__main__":
    main()
