import argparse
import json
from datetime import datetime

import torch
from torch import nn
from torch.utils.data import DataLoader

from taxonomy.encoding import load_mapping
from utils.device import get_device
from utils.embeddinggemma import get_embed_options, get_encoder_metadata, load_encoder
from utils.hashing import file_sha256
from utils.metrics import classification_metrics, print_metrics
from utils.training import get_data_metadata

from .common import ROOT, get_annotations_dir, get_artifacts_dir, load_config
from .data import build_speakers, get_indices, load_split, make_loader
from .embedding import build_vectors, get_vector_metadata, load_vectors
from .model import build_model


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

    for inputs, targets, speakers, input_mask, target_mask in loader:
        if not target_mask.any().item():
            continue

        inputs = inputs.to(device)
        targets = targets.to(device)
        speakers = speakers.to(device)
        input_mask = input_mask.to(device)
        target_mask = target_mask.to(device)

        logits = model(inputs, input_mask, speakers=speakers)
        scores = logits[target_mask].sigmoid()
        predicted = scores >= threshold
        actual = targets[target_mask].bool()

        predictions.append(predicted.cpu())
        actuals.append(actual.cpu())

    if not predictions:
        raise ValueError("評估資料沒有可用的映射答案")

    return classification_metrics(
        torch.cat(predictions, dim=0), torch.cat(actuals, dim=0), target_labels
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("article", "dialogue"))
    args = parser.parse_args()

    config = load_config(args.mode)
    splits_dir = get_annotations_dir(args.mode) / "splits"
    vectors_dir = get_artifacts_dir(args.mode) / "vectors"

    evaluate_config = config["evaluate"]
    split_name = evaluate_config["split"]
    threshold = evaluate_config["threshold"]

    device = torch.device(get_device())
    print(f"Device: {device}")

    checkpoint_path = ROOT / evaluate_config["checkpoint"]
    print(f"Checkpoint: {checkpoint_path}")
    checkpoint_sha256 = file_sha256(checkpoint_path)
    checkpoint = torch.load(
        checkpoint_path,
        map_location="cpu",
        weights_only=True,
    )
    taxonomy_config = checkpoint["taxonomy_config"]
    target_labels = checkpoint["mapping"]["target_labels"]

    model = build_model(checkpoint["model_type"], checkpoint["model_config"])
    model.load_state_dict(checkpoint["model_state"])
    model = model.to(device)

    mapping, source_to_target = load_mapping(
        taxonomy_config["mapping"], taxonomy_config["mapping_version"]
    )
    if mapping != checkpoint["mapping"]:
        raise ValueError("Mapping does not match the checkpoint snapshot")

    rows, targets = load_split(splits_dir, split_name, mapping, source_to_target)

    data_metadata = get_data_metadata(
        {split_name: splits_dir / f"long-text.{split_name}.jsonl"}
    )

    speakers = build_speakers(rows)

    embedding_config = checkpoint["embedding_config"]
    dim = embedding_config["dim"]
    vector_metadata = get_vector_metadata(
        rows, get_encoder_metadata(), get_embed_options(dim)
    )
    try:
        vectors = load_vectors(vectors_dir, split_name, vector_metadata)
    except FileNotFoundError, ValueError:
        encoder = load_encoder()
        vectors = build_vectors(
            vectors_dir,
            split_name,
            rows,
            encoder,
            vector_metadata,
            dim=dim,
            batch_size=embedding_config["batch_size"],
        )
        del encoder

    indices = get_indices(rows, dataset=evaluate_config.get("dataset", ""))
    targets = [targets[i] for i in indices]
    vectors = [vectors[i] for i in indices]
    speakers = [speakers[i] for i in indices]

    loader = make_loader(
        vectors,
        targets,
        speakers,
        batch_size=evaluate_config["batch_size"],
        shuffle=False,
        use_context=evaluate_config["use_context"],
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

    evaluation_metadata = {
        "evaluate_config": {
            key: value for key, value in evaluate_config.items() if key != "checkpoint"
        },
        "checkpoint_sha256": checkpoint_sha256,
        "data_metadata": data_metadata,
        "vector_metadata": vector_metadata,
    }
    result = {
        "metadata": evaluation_metadata,
        "checkpoint": str(checkpoint_path),
        "metrics": metrics,
    }

    evaluated_at = datetime.now().astimezone()
    result["evaluated_at"] = evaluated_at.isoformat()

    for path in sorted(checkpoint_path.parent.glob("evaluation*.json")):
        previous = json.loads(path.read_text(encoding="utf-8"))

        if previous.get("metadata") == evaluation_metadata:
            result_path = path
            break
    else:
        timestamp = evaluated_at.strftime("%Y-%m-%d_%H%M%S_%f")
        result_path = checkpoint_path.parent / f"evaluation-{timestamp}.json"

    result_path.write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(f"Saved evaluation: {result_path}")


if __name__ == "__main__":
    main()
