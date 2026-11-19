import json
from pathlib import Path


def load_taxonomy(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def validate_labels(labels: list[str], exclusive: set[str], location: str) -> None:
    if not labels:
        raise ValueError(f"{location}: empty labels")

    if len(labels) != len(set(labels)):
        raise ValueError(f"{location}: duplicate labels")

    if len(labels) > 1 and exclusive.intersection(labels):
        raise ValueError(f"{location}: exclusive label must stand alone")


def map_original_labels(
    original_labels: list[str], label_mapping: dict[str, list[str]]
) -> list[str]:
    labels = set()

    for original_label in original_labels:
        labels.update(label_mapping[original_label])

    emotion_labels = labels - {"neutral", "unknown"}
    if emotion_labels:
        return sorted(emotion_labels)

    return sorted(labels)


def merge_labels(source_labels: list[str], llm_labels: list[str]) -> list[str]:
    emotion_labels = (set(source_labels) | set(llm_labels)) - {"neutral", "unknown"}

    if emotion_labels:
        return sorted(emotion_labels)

    return list(llm_labels)


def validate_mapping(
    records: list[dict], label_mapping: dict[str, list[str]], taxonomy: list[dict]
) -> None:
    original_labels = {
        label
        for record in records
        for unit in record["units"]
        for label in unit.get("original_labels", [])
    }

    missing = original_labels - label_mapping.keys()

    if missing:
        raise ValueError(f"Missing source label mappings: {sorted(missing)}")

    allowed_labels = {label["id"] for label in taxonomy}

    mapped_labels = {label for targets in label_mapping.values() for label in targets}

    invalid = mapped_labels - allowed_labels

    if invalid:
        raise ValueError(f"Invalid source mapping targets: {sorted(invalid)}")
