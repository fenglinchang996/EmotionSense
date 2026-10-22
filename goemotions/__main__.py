"""Train or evaluate a named GoEmotions experiment.

Examples:
  uv run python -m goemotions train --run baseline-768
  uv run python -m goemotions evaluate --run baseline-768
"""

import argparse
import hashlib
import json

import torch

from .data import ekman_groups, load_splits, source_hash, targets
from .embedding import MODEL_REVISION, OUTPUT, get_vectors
from .experiment import (
    RUNS,
    aggregate,
    checkpoint_payload,
    load_head,
    score,
    score_ekman,
    train_head,
)

CHECKPOINT_DIR = OUTPUT / "checkpoints"
METRICS_PATH = OUTPUT / "metrics.json"


def checkpoint_path(run_name: str):
    return CHECKPOINT_DIR / f"{run_name}.pt"


def save_metrics(run_name: str, record: dict) -> None:
    saved = {} if not METRICS_PATH.exists() else json.loads(METRICS_PATH.read_text())
    saved[run_name] = record
    METRICS_PATH.parent.mkdir(parents=True, exist_ok=True)
    METRICS_PATH.write_text(json.dumps(saved, ensure_ascii=False, indent=2) + "\n")


def print_score(split: str, metrics: dict) -> None:
    print(
        f"{split}: loss={metrics['loss']:.4f} "
        f"P={metrics['micro_precision']:.4f} R={metrics['micro_recall']:.4f} "
        f"micro-F1={metrics['micro_f1']:.4f} "
        f"macro-P={metrics['macro_precision']:.4f} "
        f"macro-R={metrics['macro_recall']:.4f} "
        f"macro-F1={metrics['macro_f1']:.4f}",
        flush=True,
    )


def train(run_name: str) -> None:
    run = RUNS[run_name]
    labels, splits = load_splits("train", "dev")
    vectors = get_vectors(splits, run.dim, run.prompt)
    train_y = targets(splits["train"], len(labels))
    dev_y = targets(splits["dev"], len(labels))
    head, history = train_head(run, vectors["train"], train_y, vectors["dev"], dev_y)
    path = checkpoint_path(run_name)
    path.parent.mkdir(parents=True, exist_ok=True)
    torch.save(checkpoint_payload(head, run, labels, history["selected_epoch"]), path)
    checked = load_head(path, run, labels)
    with torch.inference_mode():
        if not torch.allclose(checked(vectors["dev"][:8]), head(vectors["dev"][:8])):
            raise ValueError("Checkpoint reload changed predictions")
    dev = score(checked, vectors["dev"], dev_y, labels)
    save_metrics(
        run_name,
        {
            "selected_epoch": history["selected_epoch"],
            "last_epoch": history["last_epoch"],
            "checkpoint_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            "model_revision": MODEL_REVISION,
            "prompt": run.prompt,
            "dev": aggregate(dev),
        },
    )
    print(f"{run_name}: selected epoch {history['selected_epoch']}")
    print_score("dev", dev)
    print(f"checkpoint: {path}")


def evaluate(run_name: str) -> None:
    run = RUNS[run_name]
    path = checkpoint_path(run_name)
    if not path.exists():
        raise SystemExit(f"Missing checkpoint {path}; run train --run {run_name} first")
    labels, splits = load_splits("train", "dev", "test")
    head = load_head(path, run, labels)
    vectors = get_vectors(
        {name: splits[name] for name in ("dev", "test")}, run.dim, run.prompt
    )
    groups = ekman_groups(labels)
    results = {
        name: score(head, vectors[name], targets(splits[name], len(labels)), labels)
        for name in ("dev", "test")
    }
    coarse = {
        name: score_ekman(
            head, vectors[name], targets(splits[name], len(labels)), groups
        )
        for name in ("dev", "test")
    }
    saved = torch.load(path, map_location="cpu", weights_only=True)
    save_metrics(
        run_name,
        {
            "selected_epoch": saved.get("training_epochs"),
            "checkpoint_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            "model_revision": MODEL_REVISION,
            "prompt": run.prompt,
            "source_sha256": {
                name: source_hash(f"{name}.tsv") for name in ("dev", "test")
            },
            "ekman_mapping_sha256": source_hash("ekman_mapping.json"),
            **{name: aggregate(result) for name, result in results.items()},
            "ekman": coarse,
        },
    )
    print(f"{run_name}: official test, threshold 0.5")
    print_score("dev", results["dev"])
    print_score("test", results["test"])
    print(
        f"test Ekman (28-label predictions grouped): "
        f"macro-P={coarse['test']['macro_precision']:.4f} "
        f"macro-R={coarse['test']['macro_recall']:.4f} "
        f"micro-F1={coarse['test']['micro_f1']:.4f} "
        f"macro-F1={coarse['test']['macro_f1']:.4f}"
    )


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Train or evaluate a GoEmotions experiment"
    )
    commands = parser.add_subparsers(dest="command", required=True)
    for command in ("train", "evaluate"):
        sub = commands.add_parser(command)
        sub.add_argument("--run", required=True, choices=tuple(RUNS))
    args = parser.parse_args()
    if args.command == "train":
        train(args.run)
    else:
        evaluate(args.run)


if __name__ == "__main__":
    main()
