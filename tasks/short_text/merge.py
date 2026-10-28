"""Merge short-text source annotations into short-text.full.jsonl."""

import argparse
import json
import re
from pathlib import Path

ANNOTATIONS_DIR = Path(__file__).resolve().parent / "annotations"
FULL_PATH = ANNOTATIONS_DIR / "short-text.full.jsonl"

SOURCES_DIR = ANNOTATIONS_DIR
DEFAULT_OUTPUT = FULL_PATH
SOURCE_FILENAME = re.compile(r"short-text\.([A-Za-z0-9_-]+)\.jsonl$")
RESERVED_NAMES = {"full", "train", "dev", "test"}
OUTPUT_FIELDS = ("text", "source", "scope", "labels", "taxonomy_version", "verified", "labeler")
REQUIRED_FIELDS = set(OUTPUT_FIELDS)
OPTIONAL_FIELDS = {"evidence", "source_split"}


def validate(record: object, dataset: str, location: str) -> tuple[str, str]:
    if (
        not isinstance(record, dict)
        or not REQUIRED_FIELDS <= set(record)
        or set(record) - REQUIRED_FIELDS - OPTIONAL_FIELDS
    ):
        raise ValueError(
            f"{location}: expected fields {sorted(REQUIRED_FIELDS)}, with optional {sorted(OPTIONAL_FIELDS)}"
        )
    text = record["text"]
    source = record["source"]
    scope = record["scope"]
    labels = record["labels"]
    version = record["taxonomy_version"]
    if not isinstance(text, str) or not text.strip():
        raise ValueError(f"{location}: text must be a nonempty string")
    if not isinstance(source, dict) or set(source) != {"dataset", "record_id"}:
        raise ValueError(f"{location}: source needs dataset and record_id")
    if not isinstance(scope, dict) or set(scope) != {"formats", "genres", "topics", "classified_by"}:
        raise ValueError(f"{location}: invalid scope fields")
    if "source_split" in record and (
        not isinstance(record["source_split"], str)
        or record["source_split"] not in {"train", "dev", "test"}
    ):
        raise ValueError(f"{location}: source_split must be train, dev, or test")
    if (
        not isinstance(source["dataset"], str)
        or not source["dataset"].strip()
        or source["dataset"] != dataset
    ):
        raise ValueError(f"{location}: source.dataset must be {dataset}")
    record_id = source["record_id"]
    if not isinstance(record_id, str) or not record_id.strip():
        raise ValueError(f"{location}: source.record_id must be a nonempty string")
    if (
        not isinstance(labels, list)
        or not labels
        or any(not isinstance(label, str) or not label for label in labels)
    ):
        raise ValueError(f"{location}: labels must be a nonempty list of strings")
    if len(labels) != len(set(labels)):
        raise ValueError(f"{location}: labels contain duplicates")
    if not isinstance(version, str) or not version.strip():
        raise ValueError(f"{location}: taxonomy_version must be a nonempty string")
    if not isinstance(record["verified"], bool):
        raise TypeError(f"{location}: verified must be a boolean")
    labeler = record["labeler"]
    if not isinstance(labeler, dict) or set(labeler) != {"kind", "model", "reasoning"}:
        raise ValueError(f"{location}: labeler needs kind, model, and reasoning")
    if labeler["kind"] not in {"llm", "human"}:
        raise ValueError(f"{location}: labeler.kind must be llm or human")
    if labeler["kind"] == "llm" and (
        not isinstance(labeler["model"], str) or not labeler["model"].strip()
    ):
        raise ValueError(f"{location}: LLM labeler.model must be nonempty")
    for field in ("model", "reasoning"):
        value = labeler[field]
        if value is not None and (not isinstance(value, str) or not value.strip()):
            raise ValueError(
                f"{location}: labeler.{field} must be a nonempty string or null"
            )
    if labeler["kind"] == "human" and (
        labeler["model"] is not None or labeler["reasoning"] is not None
    ):
        raise ValueError(f"{location}: human labeler cannot have model or reasoning")
    if "evidence" in record and (
        not isinstance(record["evidence"], str) or not record["evidence"].strip()
    ):
        raise ValueError(f"{location}: evidence must be a nonempty string when present")
    if labeler["kind"] == "llm" and "evidence" not in record:
        raise ValueError(f"{location}: LLM annotations require evidence")
    return text, record_id


def merge_annotations(
    sources: Path = SOURCES_DIR, output: Path = DEFAULT_OUTPUT
) -> int:
    inputs = []
    for path in sorted(sources.glob("*.jsonl")):
        if path.resolve() == output.resolve() or path.name == FULL_PATH.name:
            continue
        match = SOURCE_FILENAME.fullmatch(path.name)
        if not match or match.group(1) in RESERVED_NAMES:
            raise ValueError(
                f"Unexpected annotation filename: {path}; expected short-text.<dataset>.jsonl"
            )
        inputs.append((path, match.group(1)))
    if not inputs:
        raise FileNotFoundError(f"No source annotations under {sources}")

    records = []
    seen_text = {}
    seen_source = {}
    for path, dataset in inputs:
        with path.open(encoding="utf-8") as stream:
            for line_number, line in enumerate(stream, 1):
                location = f"{path}:{line_number}"
                try:
                    record = json.loads(line)
                except json.JSONDecodeError as error:
                    raise ValueError(
                        f"{location}: invalid JSON: {error.msg}"
                    ) from error
                text, record_id = validate(record, dataset, location)
                if text in seen_text:
                    raise ValueError(
                        f"{location}: duplicate text (first at {seen_text[text]})"
                    )
                source_key = (dataset, record_id)
                if source_key in seen_source:
                    raise ValueError(
                        f"{location}: duplicate source record (first at {seen_source[source_key]})"
                    )
                seen_text[text] = location
                seen_source[source_key] = location
                merged = {field: record[field] for field in OUTPUT_FIELDS}
                if "source_split" in record:
                    merged["source_split"] = record["source_split"]
                if "evidence" in record:
                    merged["evidence"] = record["evidence"]
                records.append(merged)

    if not records:
        raise ValueError(f"No annotation records under {sources}")
    content = "".join(
        json.dumps(record, ensure_ascii=False, separators=(",", ":")) + "\n"
        for record in records
    )
    output.parent.mkdir(parents=True, exist_ok=True)
    if not output.exists() or output.read_text(encoding="utf-8") != content:
        output.write_text(content, encoding="utf-8")
    return len(records)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--sources",
        type=Path,
        default=SOURCES_DIR,
        help="Directory containing source annotations",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT,
        help="Output canonical merged JSONL",
    )
    args = parser.parse_args()

    count = merge_annotations(sources=args.sources, output=args.output)
    print(f"Merged {count} records into {args.output}")


if __name__ == "__main__":
    main()
