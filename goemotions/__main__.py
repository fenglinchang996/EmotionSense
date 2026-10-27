"""Train and evaluate GoEmotions multi-label emotion classification experiments.

Usage:
  # Train using a preset:
  uv run python -m goemotions train --preset baseline-768

  # Train with custom parameters:
  uv run python -m goemotions train --dim 768 --lr 0.001 --epochs 20 --name my_run

  # Evaluate a checkpoint:
  uv run python -m goemotions evaluate --preset baseline-768
  uv run python -m goemotions evaluate --checkpoint artifacts/goemotions/checkpoints/baseline-768.pt
"""

import argparse
import hashlib
import json
import os
import time
from pathlib import Path

import torch
import torch.nn.functional as F
from torch import nn, optim
from torch.utils.data import DataLoader, TensorDataset

from data.sources.goemotions.reader import ekman_groups, load_splits, source_hash
from utils import classification_metrics
from utils.embeddinggemma import CLASSIFICATION_PROMPT, MODEL_ID, MODEL_REVISION

ROOT = Path(__file__).resolve().parent.parent
OUTPUT_DIR = ROOT / "artifacts" / "goemotions"
CHECKPOINT_DIR = OUTPUT_DIR / "checkpoints"
CACHE_DIR = OUTPUT_DIR / "embeddings"
LOG_FILE = OUTPUT_DIR / "experiments_log.jsonl"

DEFAULT_PROMPT = CLASSIFICATION_PROMPT
MAX_LENGTH = 512
ENCODE_BATCH = 8
FULL_DIM = 768

PRESETS: dict[str, dict] = {
    "baseline-256": {"dim": 256, "hidden": (64,), "epochs": 15, "patience": 3},
    "baseline-512": {"dim": 512, "hidden": (64,), "epochs": 15, "patience": 3},
    "baseline-768": {"dim": 768, "hidden": (64,), "epochs": 15, "patience": 3},
    "deep-768": {"dim": 768, "hidden": (128, 64), "epochs": 40, "patience": 5},
    "emotion-prompt-768": {
        "dim": 768,
        "hidden": (64,),
        "epochs": 15,
        "patience": 3,
        "prompt": "task: emotion classification | query: ",
    },
    "epoch40-512": {"dim": 512, "hidden": (64,), "epochs": 40, "save_last": True},
    "epoch40-768": {"dim": 768, "hidden": (64,), "epochs": 40, "save_last": True},
}


def make_head(dim: int, hidden: tuple[int, ...], n_labels: int) -> nn.Module:
    layers: list[nn.Module] = [nn.LayerNorm(dim)]
    curr = dim
    for h in hidden:
        layers.extend([nn.Linear(curr, h), nn.ReLU()])
        curr = h
    layers.append(nn.Linear(curr, n_labels))
    return nn.Sequential(*layers)


def make_targets(rows: list[dict], n_labels: int) -> torch.Tensor:
    targets = torch.zeros((len(rows), n_labels), dtype=torch.float32)
    for i, r in enumerate(rows):
        targets[i, list(r["labels"])] = 1.0
    return targets


def cache_path(split: str, prompt: str) -> Path:
    if prompt == DEFAULT_PROMPT:
        return CACHE_DIR / f"{split}_768.pt"
    suffix = hashlib.sha256(prompt.encode("utf-8")).hexdigest()[:8]
    return CACHE_DIR / f"{split}_768_{suffix}.pt"


def cache_metadata(split: str, rows: list[dict], prompt: str) -> dict:
    return {
        "source_sha256": source_hash(f"{split}.tsv"),
        "model_id": MODEL_ID,
        "model_revision": MODEL_REVISION,
        "prompt": prompt,
        "dim": FULL_DIM,
        "max_length": MAX_LENGTH,
        "comment_ids": [row["id"] for row in rows],
    }


def load_encoder():
    if "HF_HOME" not in os.environ and (ROOT / ".cache" / "huggingface").exists():
        os.environ["HF_HOME"] = str(ROOT / ".cache" / "huggingface")
    from transformers import AutoConfig, AutoModel, AutoTokenizer

    config = AutoConfig.from_pretrained(
        MODEL_ID, revision=MODEL_REVISION, vision_config=None, audio_config=None
    )
    tokenizer = AutoTokenizer.from_pretrained(MODEL_ID, revision=MODEL_REVISION)
    encoder = AutoModel.from_pretrained(
        MODEL_ID, revision=MODEL_REVISION, config=config, dtype=torch.float32
    ).eval()
    return tokenizer, encoder


def embed(rows: list[dict], tokenizer, encoder, split: str, prompt: str) -> torch.Tensor:
    vectors = []
    started = time.monotonic()
    for start in range(0, len(rows), ENCODE_BATCH):
        batch = [prompt + row["text"] for row in rows[start : start + ENCODE_BATCH]]
        tokens = tokenizer(batch, padding=True, truncation=True, max_length=MAX_LENGTH, return_tensors="pt")
        with torch.inference_mode():
            hidden = encoder(**tokens).last_hidden_state.float()
            mask = tokens["attention_mask"].unsqueeze(-1)
            pooled = (hidden * mask).sum(dim=1) / mask.sum(dim=1)
            vectors.append(F.normalize(pooled, p=2, dim=1))
        done = min(start + ENCODE_BATCH, len(rows))
        if done == len(rows) or done % 2000 == 0:
            print(f"{split}: embedded {done}/{len(rows)} in {time.monotonic() - started:.1f}s", flush=True)
    result = torch.cat(vectors)
    if result.shape != (len(rows), FULL_DIM) or not torch.isfinite(result).all():
        raise ValueError(f"Invalid embeddings for {split}")
    return result


def get_vectors(
    splits: dict[str, list[dict]], dim: int = FULL_DIM, prompt: str = DEFAULT_PROMPT
) -> dict[str, torch.Tensor]:
    """Reuse only vectors matching official source files and encoder settings."""
    if dim not in (256, 512, FULL_DIM):
        raise ValueError(f"Unsupported embedding dimension: {dim}")
    vectors = {}
    missing = {}
    for split, rows in splits.items():
        path = cache_path(split, prompt)
        metadata = cache_metadata(split, rows, prompt)
        if path.exists():
            saved = torch.load(path, map_location="cpu", weights_only=True)
            cached = saved.get("vectors") if isinstance(saved, dict) else None
            if (
                isinstance(saved, dict)
                and saved.get("metadata") == metadata
                and isinstance(cached, torch.Tensor)
                and cached.shape == (len(rows), FULL_DIM)
                and cached.dtype == torch.float32
                and torch.isfinite(cached).all()
            ):
                vectors[split] = cached
                continue
        missing[split] = (rows, path, metadata)
    if missing:
        tokenizer, encoder = load_encoder()
        CACHE_DIR.mkdir(parents=True, exist_ok=True)
        for split, (rows, path, metadata) in missing.items():
            vectors[split] = embed(rows, tokenizer, encoder, split, prompt)
            torch.save({"metadata": metadata, "vectors": vectors[split]}, path)
        del encoder
    return {
        split: F.normalize(vector[:, :dim], p=2, dim=1) if dim < FULL_DIM else vector
        for split, vector in vectors.items()
    }


def evaluate_split(head: nn.Module, vectors: torch.Tensor, targets: torch.Tensor, labels: list[str]) -> dict:
    head.eval()
    with torch.inference_mode():
        logits = head(vectors)
        loss = nn.BCEWithLogitsLoss()(logits, targets).item()
        preds = logits.sigmoid() >= 0.5
    metrics = classification_metrics(preds, targets.bool(), labels)
    metrics["loss"] = loss
    return metrics


def evaluate_ekman(head: nn.Module, vectors: torch.Tensor, targets: torch.Tensor, groups: dict[str, list[int]]) -> dict:
    head.eval()
    with torch.inference_mode():
        logits = head(vectors)
        preds = logits.sigmoid() >= 0.5
    actual = targets.bool()
    coarse_preds = torch.stack([preds[:, idxs].any(dim=1) for idxs in groups.values()], dim=1)
    coarse_actual = torch.stack([actual[:, idxs].any(dim=1) for idxs in groups.values()], dim=1)
    return classification_metrics(coarse_preds, coarse_actual, list(groups.keys()))


def run_train(args: argparse.Namespace) -> None:
    labels, splits = load_splits("train", "dev")
    n_labels = len(labels)

    print(f"--- Training Experiment: {args.name} ---")
    print(f"Config: dim={args.dim}, hidden={args.hidden}, lr={args.lr}, epochs={args.epochs}, batch_size={args.batch_size}")

    vectors = get_vectors(splits, dim=args.dim, prompt=args.prompt)
    train_x, train_y = vectors["train"], make_targets(splits["train"], n_labels)
    dev_x, dev_y = vectors["dev"], make_targets(splits["dev"], n_labels)

    torch.manual_seed(42)
    head = make_head(args.dim, tuple(args.hidden), n_labels)
    optimizer = optim.AdamW(head.parameters(), lr=args.lr)
    criterion = nn.BCEWithLogitsLoss()
    dataset = TensorDataset(train_x, train_y)
    loader = DataLoader(dataset, batch_size=args.batch_size, shuffle=True)

    best_dev_loss = float("inf")
    best_state = None
    best_epoch = 0

    for epoch in range(1, args.epochs + 1):
        head.train()
        total_loss = 0.0
        for bx, by in loader:
            optimizer.zero_grad()
            loss = criterion(head(bx), by)
            loss.backward()
            optimizer.step()
            total_loss += loss.item() * len(bx)
        avg_train_loss = total_loss / len(train_x)

        dev_metrics = evaluate_split(head, dev_x, dev_y, labels)
        dev_loss = dev_metrics["loss"]

        if dev_loss < best_dev_loss:
            best_dev_loss = dev_loss
            best_epoch = epoch
            best_state = {k: v.detach().clone() for k, v in head.state_dict().items()}
            improved = "*"
        else:
            improved = ""

        print(
            f"Epoch {epoch:2d}/{args.epochs}: train_loss={avg_train_loss:.4f} "
            f"dev_loss={dev_loss:.4f} dev_micro_f1={dev_metrics['micro_f1']:.4f} "
            f"dev_macro_f1={dev_metrics['macro_f1']:.4f} {improved}"
        )

        if not args.save_last and args.patience and (epoch - best_epoch >= args.patience):
            print(f"Early stopping triggered at epoch {epoch} (best epoch: {best_epoch})")
            break

    if not args.save_last and best_state is not None:
        head.load_state_dict(best_state)
        selected_epoch = best_epoch
    else:
        selected_epoch = args.epochs

    CHECKPOINT_DIR.mkdir(parents=True, exist_ok=True)
    ckpt_path = CHECKPOINT_DIR / f"{args.name}.pt"
    payload = {
        "state_dict": head.state_dict(),
        "architecture": [args.dim, *args.hidden, n_labels],
        "dim": args.dim,
        "labels": labels,
        "selected_epoch": selected_epoch,
        "prompt": args.prompt,
        "model_revision": MODEL_REVISION,
        "training_source_sha256": {
            "train": source_hash("train.tsv"),
            "dev": source_hash("dev.tsv"),
        },
    }
    torch.save(payload, ckpt_path)
    print(f"\nSaved checkpoint to {ckpt_path} (selected epoch {selected_epoch})")

    # Evaluate on dev
    dev_final = evaluate_split(head, dev_x, dev_y, labels)
    print(f"Dev Final -> Micro-F1: {dev_final['micro_f1']:.4f}, Macro-F1: {dev_final['macro_f1']:.4f}")

    # Append to experiment log
    log_entry = {
        "name": args.name,
        "dim": args.dim,
        "hidden": list(args.hidden),
        "lr": args.lr,
        "epochs": args.epochs,
        "selected_epoch": selected_epoch,
        "dev_loss": dev_final["loss"],
        "dev_micro_f1": dev_final["micro_f1"],
        "dev_macro_f1": dev_final["macro_f1"],
    }
    with LOG_FILE.open("a", encoding="utf-8") as f:
        f.write(json.dumps(log_entry) + "\n")


def run_evaluate(args: argparse.Namespace) -> None:
    ckpt_path = Path(args.checkpoint) if args.checkpoint else CHECKPOINT_DIR / f"{args.preset}.pt"
    if not ckpt_path.exists():
        raise FileNotFoundError(f"Checkpoint not found: {ckpt_path}")

    ckpt = torch.load(ckpt_path, map_location="cpu", weights_only=True)
    if ckpt.get("model_revision", MODEL_REVISION) != MODEL_REVISION:
        raise ValueError(f"Checkpoint model revision differs from the encoder: {ckpt_path}")
    for split, expected in ckpt.get("training_source_sha256", {}).items():
        if source_hash(f"{split}.tsv") != expected:
            raise ValueError(f"Checkpoint training source changed: {split}.tsv")
    labels = ckpt["labels"]
    dim = ckpt["dim"]
    arch = ckpt["architecture"]
    hidden = tuple(arch[1:-1])
    prompt = ckpt.get("prompt", DEFAULT_PROMPT)

    print(f"--- Evaluating Checkpoint: {ckpt_path.name} ---")
    print(f"Model: dim={dim}, hidden={hidden}, prompt={prompt!r}")

    head = make_head(dim, hidden, len(labels))
    head.load_state_dict(ckpt["state_dict"])

    source_labels, splits = load_splits("dev", "test")
    if labels != source_labels:
        raise ValueError(f"Checkpoint labels differ from the current GoEmotions source: {ckpt_path}")
    vectors = get_vectors(splits, dim=dim, prompt=prompt)
    groups = ekman_groups(labels)

    for split_name in ("dev", "test"):
        y = make_targets(splits[split_name], len(labels))
        m = evaluate_split(head, vectors[split_name], y, labels)
        print(f"\n[{split_name.upper()} - 28 classes]")
        print(f"  Loss:            {m['loss']:.4f}")
        print(f"  Micro Precision: {m['micro_precision']:.4f} | Recall: {m['micro_recall']:.4f} | F1: {m['micro_f1']:.4f}")
        print(f"  Macro Precision: {m['macro_precision']:.4f} | Recall: {m['macro_recall']:.4f} | F1: {m['macro_f1']:.4f}")

        ek = evaluate_ekman(head, vectors[split_name], y, groups)
        print(f"[{split_name.upper()} - Ekman 7 groups (posthoc)]")
        print(f"  Micro Precision: {ek['micro_precision']:.4f} | Recall: {ek['micro_recall']:.4f} | F1: {ek['micro_f1']:.4f}")
        print(f"  Macro Precision: {ek['macro_precision']:.4f} | Recall: {ek['macro_recall']:.4f} | F1: {ek['macro_f1']:.4f}")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)

    # Train subparser
    t_parser = sub.add_parser("train", help="Train a GoEmotions classifier")
    t_parser.add_argument("--preset", choices=list(PRESETS.keys()), help="Load base settings from a named preset")
    t_parser.add_argument("--name", type=str, help="Experiment/checkpoint name (defaults to preset name)")
    t_parser.add_argument("--dim", type=int, choices=[256, 512, 768], help="Vector dimension")
    t_parser.add_argument("--hidden", type=int, nargs="+", help="Hidden layer dimensions, e.g. --hidden 64")
    t_parser.add_argument("--lr", type=float, default=0.001, help="Learning rate (default: 0.001)")
    t_parser.add_argument("--epochs", type=int, help="Maximum epochs")
    t_parser.add_argument("--batch-size", type=int, default=256, help="Batch size (default: 256)")
    t_parser.add_argument("--patience", type=int, help="Early stopping patience (default: 3)")
    t_parser.add_argument("--save-last", action="store_true", help="Save the final epoch weights instead of best dev loss")
    t_parser.add_argument("--prompt", type=str, help="Instruction prompt for embedding")

    # Evaluate subparser
    e_parser = sub.add_parser("evaluate", help="Evaluate a checkpoint on dev and test sets")
    e_parser.add_argument("--preset", choices=list(PRESETS.keys()), help="Evaluate preset checkpoint from artifacts/")
    e_parser.add_argument("--checkpoint", type=str, help="Path to checkpoint .pt file")

    args = parser.parse_args()

    # Apply preset defaults for train
    if args.command == "train":
        preset_cfg = PRESETS.get(args.preset, {}) if args.preset else {}
        if args.name is None:
            args.name = args.preset or f"run_dim{args.dim or 768}"
        if args.dim is None:
            args.dim = preset_cfg.get("dim", 768)
        if args.hidden is None:
            args.hidden = preset_cfg.get("hidden", (64,))
        if args.epochs is None:
            args.epochs = preset_cfg.get("epochs", 15)
        if args.patience is None and not args.save_last:
            args.patience = preset_cfg.get("patience", 3)
        if args.prompt is None:
            args.prompt = preset_cfg.get("prompt", DEFAULT_PROMPT)
        if not args.save_last:
            args.save_last = preset_cfg.get("save_last", False)

    elif args.command == "evaluate":
        if not args.preset and not args.checkpoint:
            parser.error("Either --preset or --checkpoint must be specified for evaluate")

    return args


def main() -> None:
    args = parse_args()
    if args.command == "train":
        run_train(args)
    elif args.command == "evaluate":
        run_evaluate(args)


if __name__ == "__main__":
    main()
