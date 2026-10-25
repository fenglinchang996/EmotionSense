"""Merge per-source short-text annotations into one derived JSONL file."""

import json
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent
SOURCES = DATA / "sources"
OUTPUT = DATA / "annotations" / "short-text.jsonl"
OUTPUT_FIELDS = ("text", "source", "labels", "taxonomy_version", "verified", "labeler")
REQUIRED_FIELDS = set(OUTPUT_FIELDS)
OPTIONAL_FIELDS = {"evidence"}


def validate(record: object, dataset: str, location: str) -> tuple[str, str]:
    if not isinstance(record, dict) or not REQUIRED_FIELDS <= set(record) or set(record) - REQUIRED_FIELDS - OPTIONAL_FIELDS:
        raise ValueError(f"{location}: expected fields {sorted(REQUIRED_FIELDS)}, with optional evidence")
    text = record["text"]
    source = record["source"]
    labels = record["labels"]
    version = record["taxonomy_version"]
    if not isinstance(text, str) or not text.strip():
        raise ValueError(f"{location}: text must be a nonempty string")
    if not isinstance(source, dict) or set(source) != {"dataset", "record_id"}:
        raise ValueError(f"{location}: source needs dataset and record_id")
    if source["dataset"] != dataset:
        raise ValueError(f"{location}: source.dataset must be {dataset}")
    record_id = source["record_id"]
    if not isinstance(record_id, str) or not record_id.strip():
        raise ValueError(f"{location}: source.record_id must be a nonempty string")
    if not isinstance(labels, list) or not labels or any(not isinstance(label, str) or not label for label in labels):
        raise ValueError(f"{location}: labels must be a nonempty list of strings")
    if len(labels) != len(set(labels)) or (len(labels) > 1 and ({"neutral", "unknown"} & set(labels))):
        raise ValueError(f"{location}: labels contain duplicates or combine neutral/unknown with other labels")
    if not isinstance(version, str) or not version.strip():
        raise ValueError(f"{location}: taxonomy_version must be a nonempty string")
    if not isinstance(record["verified"], bool):
        raise ValueError(f"{location}: verified must be a boolean")
    labeler = record["labeler"]
    if not isinstance(labeler, dict) or set(labeler) != {"kind", "tool", "model", "reasoning", "instruction_version"}:
        raise ValueError(f"{location}: labeler needs kind, tool, model, reasoning and instruction_version")
    if labeler["kind"] not in {"llm", "human"}:
        raise ValueError(f"{location}: labeler.kind must be llm or human")
    if labeler["kind"] == "llm" and (not isinstance(labeler["tool"], str) or not labeler["tool"].strip()):
        raise ValueError(f"{location}: LLM labeler.tool must be nonempty")
    for field in ("tool", "model", "reasoning", "instruction_version"):
        value = labeler[field]
        if value is not None and (not isinstance(value, str) or not value.strip()):
            raise ValueError(f"{location}: labeler.{field} must be a nonempty string or null")
    if labeler["kind"] == "human" and (labeler["model"] is not None or labeler["reasoning"] is not None):
        raise ValueError(f"{location}: human labeler cannot have model or reasoning")
    if "evidence" in record and (not isinstance(record["evidence"], str) or not record["evidence"].strip()):
        raise ValueError(f"{location}: evidence must be a nonempty string when present")
    if labeler["kind"] == "llm" and "evidence" not in record:
        raise ValueError(f"{location}: LLM annotations require evidence")
    return text, record_id


def merge_annotations(sources: Path = SOURCES, output: Path = OUTPUT) -> int:
    inputs = sorted(sources.glob("*/annotations/short-text.jsonl"))
    if not inputs:
        raise FileNotFoundError(f"No source annotations under {sources}")

    records = []
    seen_text = {}
    seen_source = {}
    for path in inputs:
        dataset = path.parent.parent.name
        with path.open(encoding="utf-8") as stream:
            for line_number, line in enumerate(stream, 1):
                location = f"{path}:{line_number}"
                try:
                    record = json.loads(line)
                except json.JSONDecodeError as error:
                    raise ValueError(f"{location}: invalid JSON: {error.msg}") from error
                text, record_id = validate(record, dataset, location)
                if text in seen_text:
                    raise ValueError(f"{location}: duplicate text (first at {seen_text[text]})")
                source_key = (dataset, record_id)
                if source_key in seen_source:
                    raise ValueError(f"{location}: duplicate source record (first at {seen_source[source_key]})")
                seen_text[text] = location
                seen_source[source_key] = location
                merged = {field: record[field] for field in OUTPUT_FIELDS}
                if "evidence" in record:
                    merged["evidence"] = record["evidence"]
                records.append(merged)

    content = "".join(json.dumps(record, ensure_ascii=False, separators=(",", ":")) + "\n" for record in records)
    output.parent.mkdir(parents=True, exist_ok=True)
    if not output.exists() or output.read_text(encoding="utf-8") != content:
        output.write_text(content, encoding="utf-8")
    return len(records)


if __name__ == "__main__":
    print(f"Merged {merge_annotations()} records into {OUTPUT}")
