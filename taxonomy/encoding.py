"""Validate label mappings and encode taxonomy labels for model targets."""

import json
from pathlib import Path

from utils.jsonl import read_jsonl

TAXONOMY_DIR = Path(__file__).resolve().parent
TAXONOMY_VERSION = "fine"


def _build_source_to_target(grouped: dict, location: str) -> dict[str, str]:
    """Reverse grouped rules, checking that each source has one target."""
    source_to_target = {}
    for target, sources in grouped.items():
        if (
            not isinstance(sources, list)
            or not sources
            or any(not isinstance(source, str) or not source for source in sources)
        ):
            raise ValueError(
                f"{location}: {target}: source labels must be a nonempty list of strings"
            )
        for source in sources:
            if source in source_to_target:
                raise ValueError(
                    f"{location}: duplicate source label {source}: "
                    f"{source_to_target[source]} and {target}"
                )
            source_to_target[source] = target
    return source_to_target


def check_mapping(
    mapping: dict,
    label_ids: list[str],
    source_version: str,
    target_version: str,
    mapping_version: str,
    mapping_path: Path,
) -> dict[str, str]:
    """Validate grouped rules and build a source-to-target lookup."""
    location = str(mapping_path)
    if not label_ids or len(label_ids) != len(set(label_ids)):
        raise ValueError(f"{location}: source taxonomy IDs must be nonempty and unique")
    for field, expected in (
        ("source_version", source_version),
        ("target_version", target_version),
        ("mapping_version", mapping_version),
    ):
        if mapping.get(field) != expected:
            raise ValueError(f"{location}: {field} must be {expected}")
    target_ids = mapping.get("target_labels")
    if (
        not isinstance(target_ids, list)
        or not target_ids
        or any(not isinstance(item, str) or not item for item in target_ids)
        or len(target_ids) != len(set(target_ids))
    ):
        raise ValueError(
            f"{location}: target_labels must be a nonempty list of unique strings"
        )

    grouped = mapping.get("target_to_sources")
    if not isinstance(grouped, dict):
        raise TypeError(f"{location}: target_to_sources must be an object")
    if set(grouped) != set(target_ids):
        raise ValueError(
            f"{location}: missing output classes {sorted(set(target_ids) - set(grouped))}; "
            f"extra output classes {sorted(set(grouped) - set(target_ids))}"
        )

    source_to_target = _build_source_to_target(grouped, location)

    unmapped = mapping.get("unmapped_sources", [])
    if (
        not isinstance(unmapped, list)
        or any(not isinstance(source, str) or not source for source in unmapped)
        or len(unmapped) != len(set(unmapped))
    ):
        raise ValueError(
            f"{location}: unmapped_sources must be a list of unique strings"
        )
    overlap = set(source_to_target) & set(unmapped)
    if overlap:
        raise ValueError(
            f"{location}: mapped and unmapped source labels overlap: {sorted(overlap)}"
        )
    source_ids = set(label_ids)
    covered = set(source_to_target) | set(unmapped)
    if covered != source_ids:
        raise ValueError(
            f"{location}: missing source labels {sorted(source_ids - covered)}; "
            f"extra source labels {sorted(covered - source_ids)}"
        )
    return source_to_target


def map_labels(labels: list[str], source_to_target: dict[str, str]) -> list[str]:
    """Map source labels to unique target labels, preserving their first occurrence."""
    mapped = []
    seen = set()
    for label in labels:
        if label not in source_to_target:
            raise ValueError(f"Cannot map source label: {label}")
        target = source_to_target[label]
        if target not in seen:
            mapped.append(target)
            seen.add(target)
    return mapped


def multi_hot(mapped_labels: list[str], target_labels: list[str]) -> list[int]:
    """Encode mapped target labels using the mapping's fixed label order."""
    target_index = {label: index for index, label in enumerate(target_labels)}
    encoded = [0] * len(target_labels)
    for label in mapped_labels:
        encoded[target_index[label]] = 1
    return encoded


def load_mapping(name: str, version: str) -> tuple[dict, dict[str, str]]:
    taxonomy_path = TAXONOMY_DIR / f"taxonomy-{TAXONOMY_VERSION}.jsonl"
    taxonomy = read_jsonl(taxonomy_path)
    label_ids = [item["id"] for item in taxonomy]

    mapping_path = TAXONOMY_DIR / f"mapping-{TAXONOMY_VERSION}-to-{name}-{version}.json"
    mapping = json.loads(mapping_path.read_text(encoding="utf-8"))
    source_to_target = check_mapping(
        mapping, label_ids, TAXONOMY_VERSION, name, version, mapping_path
    )
    return mapping, source_to_target
