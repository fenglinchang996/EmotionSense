"""Validate label mappings and encode taxonomy labels for model targets."""

from pathlib import Path


def check_mapping(
    mapping: dict, label_ids: list[str], taxonomy_version: str, mapping_path: Path
) -> dict[str, str]:
    """Validate grouped rules and build a source-to-target lookup."""
    location = str(mapping_path)
    if mapping.get("taxonomy_version") != taxonomy_version:
        raise ValueError(f"{location}: taxonomy_version must be {taxonomy_version}")
    if not isinstance(mapping.get("mapping_id"), str) or not mapping["mapping_id"]:
        raise ValueError(f"{location}: mapping_id must be a nonempty string")
    if not isinstance(mapping.get("mapping_version"), str) or not mapping["mapping_version"]:
        raise ValueError(f"{location}: mapping_version must be a nonempty string")
    target_ids = mapping.get("target_labels")
    if (
        not isinstance(target_ids, list)
        or not target_ids
        or any(not isinstance(item, str) or not item for item in target_ids)
        or len(target_ids) != len(set(target_ids))
    ):
        raise ValueError(f"{location}: target_labels must be a nonempty list of unique strings")

    grouped = mapping.get("target_to_sources")
    if not isinstance(grouped, dict):
        raise TypeError(f"{location}: target_to_sources must be an object")
    if set(grouped) != set(target_ids):
        raise ValueError(
            f"{location}: missing output classes {sorted(set(target_ids) - set(grouped))}; "
            f"extra output classes {sorted(set(grouped) - set(target_ids))}"
        )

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

    unmapped = mapping.get("unmapped_sources", [])
    if (
        not isinstance(unmapped, list)
        or any(not isinstance(source, str) or not source for source in unmapped)
        or len(unmapped) != len(set(unmapped))
    ):
        raise ValueError(f"{location}: unmapped_sources must be a list of unique strings")
    overlap = set(source_to_target) & set(unmapped)
    if overlap:
        raise ValueError(f"{location}: mapped and unmapped source labels overlap: {sorted(overlap)}")
    source_ids = set(label_ids)
    covered = set(source_to_target) | set(unmapped)
    if covered != source_ids:
        raise ValueError(
            f"{location}: missing source labels {sorted(source_ids - covered)}; "
            f"extra source labels {sorted(covered - source_ids)}"
        )
    return source_to_target


def map_labels(
    labels: list[str], source_to_target: dict[str, str], target_labels: list[str]
) -> list[str]:
    """Map source IDs to unique target IDs in the mapping's fixed order."""
    mapped = set()
    for label in labels:
        if label not in source_to_target:
            raise ValueError(f"Cannot map source label: {label}")
        mapped.add(source_to_target[label])
    unknown = mapped - set(target_labels)
    if unknown:
        raise ValueError(f"Unknown target labels: {sorted(unknown)}")
    return [target for target in target_labels if target in mapped]


def multi_hot(mapped_labels: list[str], target_labels: list[str]) -> list[int]:
    """Encode mapped target IDs using the mapping's fixed label order."""
    selected = set(mapped_labels)
    unknown = selected - set(target_labels)
    if unknown:
        raise ValueError(f"Unknown target labels: {sorted(unknown)}")
    return [int(target in selected) for target in target_labels]
