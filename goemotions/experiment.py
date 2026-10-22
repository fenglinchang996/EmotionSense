"""Shared classifier and training loop for the GoEmotions runs."""

from dataclasses import dataclass

import torch
from torch import nn

from .data import SEED
from .embedding import EMOTION_PROMPT, MAX_LENGTH, MODEL_ID, MODEL_REVISION, PROMPT

TRAIN_BATCH = 256


@dataclass(frozen=True)
class Run:
    name: str
    dim: int
    hidden: tuple[int, ...]
    max_epochs: int
    selection: str  # "best_dev_loss" or "last"
    patience: int | None = None
    prompt: str = PROMPT


RUNS = {
    "baseline-256": Run("baseline-256", 256, (64,), 15, "best_dev_loss", 3),
    "baseline-512": Run("baseline-512", 512, (64,), 15, "best_dev_loss", 3),
    "baseline-768": Run("baseline-768", 768, (64,), 15, "best_dev_loss", 3),
    "deep-768": Run("deep-768", 768, (128, 64), 40, "best_dev_loss"),
    "epoch40-512": Run("epoch40-512", 512, (64,), 40, "last"),
    "epoch40-768": Run("epoch40-768", 768, (64,), 40, "last"),
    "emotion-prompt-768": Run(
        "emotion-prompt-768",
        768,
        (64,),
        15,
        "best_dev_loss",
        3,
        prompt=EMOTION_PROMPT,
    ),
}


def make_head(run: Run, n_labels: int) -> nn.Module:
    layers: list[nn.Module] = [nn.LayerNorm(run.dim)]
    input_dim = run.dim
    for width in run.hidden:
        layers.extend((nn.Linear(input_dim, width), nn.ReLU()))
        input_dim = width
    layers.append(nn.Linear(input_dim, n_labels))
    return nn.Sequential(*layers)


def train_head(run: Run, train_x, train_y, dev_x, dev_y) -> tuple[nn.Module, dict]:
    torch.manual_seed(SEED)
    head = make_head(run, train_y.shape[1])
    criterion = nn.BCEWithLogitsLoss()
    optimizer = torch.optim.AdamW(head.parameters(), lr=0.001)
    best_state = None
    best_epoch = 0
    best_dev_loss = float("inf")
    selected_train_loss = float("nan")
    first_train_loss = float("nan")
    final_epoch = 0

    for epoch in range(1, run.max_epochs + 1):
        final_epoch = epoch
        head.train()
        order = torch.randperm(len(train_x))
        total_loss = 0.0
        for start in range(0, len(order), TRAIN_BATCH):
            batch = order[start : start + TRAIN_BATCH]
            loss = criterion(head(train_x[batch]), train_y[batch])
            optimizer.zero_grad(set_to_none=True)
            loss.backward()
            optimizer.step()
            total_loss += loss.item() * len(batch)
        train_loss = total_loss / len(train_x)
        if epoch == 1:
            first_train_loss = train_loss
        head.eval()
        with torch.inference_mode():
            dev_loss = criterion(head(dev_x), dev_y).item()
        if not torch.isfinite(torch.tensor([train_loss, dev_loss])).all():
            raise ValueError("Non-finite training loss")

        margin = 1e-5 if run.patience is not None else 0.0
        if dev_loss < best_dev_loss - margin:
            best_dev_loss = dev_loss
            best_epoch = epoch
            selected_train_loss = train_loss
            best_state = {
                key: value.detach().clone() for key, value in head.state_dict().items()
            }
        elif run.patience is not None and epoch - best_epoch >= run.patience:
            break

    if run.selection == "best_dev_loss":
        head.load_state_dict(best_state)
        selected_epoch = best_epoch
    else:
        selected_epoch = final_epoch
        selected_train_loss = train_loss
        best_dev_loss = dev_loss
    head.eval()
    return head, {
        "selected_epoch": selected_epoch,
        "last_epoch": final_epoch,
        "first_train_loss": first_train_loss,
        "selected_train_loss": selected_train_loss,
        "dev_loss": best_dev_loss,
    }


def checkpoint_payload(
    head: nn.Module, run: Run, labels: list[str], epoch: int
) -> dict:
    return {
        "state_dict": head.state_dict(),
        "labels": labels,
        "model_id": MODEL_ID,
        "model_revision": MODEL_REVISION,
        "dim": run.dim,
        "prompt": run.prompt,
        "max_length": MAX_LENGTH,
        "architecture": [run.dim, *run.hidden, len(labels)],
        "training_epochs": epoch,
        "checkpoint_selection": run.selection,
    }


def load_head(path, run: Run, labels: list[str]) -> nn.Module:
    saved = torch.load(path, map_location="cpu", weights_only=True)
    expected = {
        "labels": labels,
        "model_id": MODEL_ID,
        "model_revision": MODEL_REVISION,
        "dim": run.dim,
        "prompt": run.prompt,
        "max_length": MAX_LENGTH,
    }
    if any(saved.get(key) != value for key, value in expected.items()):
        raise ValueError(f"Checkpoint settings do not match {run.name}: {path}")
    architecture = saved.get("architecture")
    if architecture is not None and architecture != [run.dim, *run.hidden, len(labels)]:
        raise ValueError(f"Checkpoint architecture does not match {run.name}: {path}")
    if run.selection == "last" and saved.get("training_epochs") != run.max_epochs:
        raise ValueError(f"Checkpoint is not the final epoch of {run.name}: {path}")
    head = make_head(run, len(labels))
    head.load_state_dict(saved["state_dict"])
    head.eval()
    return head


def score(
    head: nn.Module, vectors: torch.Tensor, truth: torch.Tensor, labels: list[str]
) -> dict:
    with torch.inference_mode():
        logits = head(vectors)
        if not torch.isfinite(logits).all():
            raise ValueError("Non-finite classifier logits")
        loss = nn.BCEWithLogitsLoss()(logits, truth).item()
        predicted = logits.sigmoid() >= 0.5
    return {"loss": loss, **classification_metrics(predicted, truth.bool(), labels)}


def classification_metrics(
    predicted: torch.Tensor, actual: torch.Tensor, labels: list[str]
) -> dict:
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


def score_ekman(
    head: nn.Module,
    vectors: torch.Tensor,
    truth: torch.Tensor,
    groups: dict[str, list[int]],
) -> dict:
    """Evaluate a 28-label head after OR projection to seven coarse labels."""
    with torch.inference_mode():
        logits = head(vectors)
        if not torch.isfinite(logits).all():
            raise ValueError("Non-finite classifier logits")
        predicted = logits.sigmoid() >= 0.5
    actual = truth.bool()
    coarse_predicted = torch.stack(
        [predicted[:, indices].any(dim=1) for indices in groups.values()], dim=1
    )
    coarse_actual = torch.stack(
        [actual[:, indices].any(dim=1) for indices in groups.values()], dim=1
    )
    return classification_metrics(coarse_predicted, coarse_actual, list(groups))


def aggregate(metrics: dict) -> dict:
    return {key: value for key, value in metrics.items() if key != "per_label"}
