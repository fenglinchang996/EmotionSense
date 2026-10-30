"""Validate, inspect, and summarize source short-text annotations against prepared texts and taxonomy."""

import argparse
from datetime import datetime, timezone
import json
import re
from pathlib import Path

from taxonomy.encoding import check_mapping

ROOT = Path(__file__).resolve().parent.parent.parent
SOURCES = ROOT / "data" / "sources"

TAXONOMY_PATH = ROOT / "taxonomy" / "taxonomy-fine.jsonl"
TAXONOMY_VERSION = "fine"
LABEL_KINDS = frozenset({"emotion", "relational", "appraisal", "motivation", "cognitive", "status"})

FAMILY_MAPPING_PATH = ROOT / "taxonomy" / "mapping-fine-to-family-v1.json"
GO_MAPPING_PATH = ROOT / "taxonomy" / "mapping-fine-to-go-v1.json"
GO_COMPACT_MAPPING_PATH = ROOT / "taxonomy" / "mapping-fine-to-go-compact-v1.json"
GO_TAXONOMY_PATH = ROOT / "taxonomy" / "taxonomy-go.jsonl"

OUTPUT_FIELDS = ("text", "source", "labels", "taxonomy_version", "verified", "labeler")
REQUIRED_FIELDS = set(OUTPUT_FIELDS)
OPTIONAL_FIELDS = {"evidence", "source_split", "recorded_at", "change_reason"}


def parse_recorded_at(value: str) -> datetime:
    """Read a UTC timestamp; timestamps are assigned only by the save tool."""
    if not isinstance(value, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,6})?Z", value):
        raise ValueError("recorded_at must be an ISO 8601 UTC timestamp ending in Z")
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def decision_key(record: dict, version: str) -> tuple[str, str, str]:
    """Dataset is scoped by the reader; text identity is exact, never normalized."""
    return record["source"]["record_id"], record["text"], version


def decision_path(dataset: str, sources_dir: Path = SOURCES) -> Path:
    return sources_dir / dataset / "short_text" / "annotations.jsonl"


def prepared_path(dataset: str, sources_dir: Path = SOURCES) -> Path:
    return sources_dir / dataset / "short_text" / "prepared.jsonl"


def read_jsonl(path: Path) -> list[dict]:
    """Read JSON Lines; include the file and line number in parse errors."""
    rows = []
    with path.open(encoding="utf-8") as stream:
        for line_number, line in enumerate(stream, 1):
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError as error:
                raise ValueError(f"{path}:{line_number}: {error.msg}") from error
    return rows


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
    labels = record["labels"]
    version = record["taxonomy_version"]
    if not isinstance(text, str) or not text.strip():
        raise ValueError(f"{location}: text must be a nonempty string")
    if not isinstance(source, dict) or set(source) != {"dataset", "record_id"}:
        raise ValueError(f"{location}: source needs dataset and record_id")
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
    if "recorded_at" in record:
        try:
            parse_recorded_at(record["recorded_at"])
        except ValueError as error:
            raise ValueError(f"{location}: invalid recorded_at: {error}") from error
    if "change_reason" in record and (
        not isinstance(record["change_reason"], str) or not record["change_reason"].strip()
    ):
        raise ValueError(f"{location}: change_reason must be a nonempty string when present")
    return text, record_id


def read_prepared(path: Path, dataset: str) -> list[dict]:
    rows = []
    seen_ids = set()
    seen_text = set()
    with path.open(encoding="utf-8") as stream:
        for number, line in enumerate(stream, 1):
            location = f"{path}:{number}"
            try:
                row = json.loads(line)
            except json.JSONDecodeError as error:
                raise ValueError(f"{location}: invalid JSON: {error.msg}") from error
            if (
                not isinstance(row, dict)
                or not {"text", "source"} <= set(row)
                or set(row) - {"text", "source", "source_split"}
            ):
                raise ValueError(f"{location}: expected text and source, with optional source_split")
            text = row["text"]
            source = row["source"]
            if not isinstance(text, str) or not text.strip():
                raise ValueError(f"{location}: text must be nonempty")
            if (
                not isinstance(source, dict)
                or set(source) != {"dataset", "record_id"}
                or source["dataset"] != dataset
                or not isinstance(source["record_id"], str)
                or not source["record_id"].strip()
            ):
                raise ValueError(f"{location}: invalid source for {dataset}")
            if "source_split" in row and (
                not isinstance(row["source_split"], str)
                or row["source_split"] not in {"train", "dev", "test"}
            ):
                raise ValueError(f"{location}: source_split must be train, dev, or test")
            record_id = source["record_id"]
            if record_id in seen_ids or text in seen_text:
                raise ValueError(f"{location}: duplicate source record or text")
            seen_ids.add(record_id)
            seen_text.add(text)
            rows.append(row)
    if not rows:
        raise ValueError(f"{path}: no prepared records")
    if any("source_split" in row for row in rows) and any("source_split" not in row for row in rows):
        raise ValueError(f"{path}: source_split must be present for every record when used")
    return rows


def same_decision(left: dict, right: dict) -> bool:
    """Compare answers/provenance, ignoring save metadata and label order."""
    def content(row: dict) -> dict:
        return {**{k: v for k, v in row.items() if k not in {"recorded_at", "change_reason"}}, "labels": sorted(row["labels"])}
    return content(left) == content(right)


def read_decisions(path: Path, dataset: str) -> dict[tuple[str, str, str], list[dict]]:
    """Group exact texts by taxonomy, ordered oldest to newest in memory.

    Timestamped decisions follow legacy rows. Legacy order remains file order;
    the source file is never rewritten. Repeated legacy answers remain readable.
    """
    decisions = {}
    with path.open(encoding="utf-8") as stream:
        for number, line in enumerate(stream, 1):
            location = f"{path}:{number}"
            try:
                row = json.loads(line)
            except json.JSONDecodeError as error:
                raise ValueError(f"{location}: invalid JSON: {error.msg}") from error
            if isinstance(row, dict) and "source_split" in row:
                raise ValueError(f"{location}: source_split belongs in prepared, not annotations")
            validate(row, dataset, location)
            key = decision_key(row, row["taxonomy_version"])
            revisions = decisions.setdefault(key, [])
            revisions.append(row)
    for key, revisions in decisions.items():
        timestamps = [parse_recorded_at(row["recorded_at"]) for row in revisions if "recorded_at" in row]
        if len(set(timestamps)) != len(timestamps):
            raise ValueError(f"{path}: duplicate recorded_at for record {key[0]} in taxonomy {key[2]}")
        revisions.sort(key=lambda row: (
            "recorded_at" in row,
            parse_recorded_at(row["recorded_at"]) if "recorded_at" in row else datetime.min.replace(tzinfo=timezone.utc),
        ))
    return decisions


def load_annotation_taxonomy(version: str, path: Path | None = None) -> list[dict]:
    """Resolve and validate the same taxonomy before selection and saving."""
    if not isinstance(version, str) or not version.strip():
        raise ValueError("taxonomy_version must be nonempty")
    if path is None:
        if version != TAXONOMY_VERSION:
            raise ValueError("A different taxonomy version requires --taxonomy with its label definitions")
        path = TAXONOMY_PATH
    taxonomy = read_jsonl(path)
    ids = [item.get("id") if isinstance(item, dict) else None for item in taxonomy]
    if not ids or any(not isinstance(label, str) or not label.strip() for label in ids):
        raise ValueError(f"{path}: taxonomy must contain nonempty label IDs")
    if len(ids) != len(set(ids)):
        raise ValueError(f"{path}: duplicate taxonomy label IDs")
    check_labels([], taxonomy, path, version, taxonomy_path=path)
    return taxonomy


def check_labels(rows: list[dict], taxonomy: list[dict], path: Path, version: str = TAXONOMY_VERSION, *, taxonomy_path: Path = TAXONOMY_PATH) -> None:
    """Check that every annotation uses valid taxonomy labels."""
    label_id_set = {item["id"] for item in taxonomy}
    for item in taxonomy:
        kind = item.get("label_kind")
        if not isinstance(kind, str) or kind not in LABEL_KINDS:
            raise ValueError(
                f"{taxonomy_path}: {item['id']}: label_kind must be one of {sorted(LABEL_KINDS)}"
            )
        if "auxiliary_kind" in item:
            raise ValueError(
                f"{taxonomy_path}: {item['id']}: auxiliary_kind is not supported; use label_kind"
            )
        if "exclusive" in item and not isinstance(item["exclusive"], bool):
            raise ValueError(f"{taxonomy_path}: {item['id']}: exclusive must be a boolean")
    exclusive_ids = {item["id"] for item in taxonomy if item.get("exclusive", False)}
    for row_number, row in enumerate(rows, 1):
        labels = row["labels"]
        location = f"{path}:{row_number}"
        if not isinstance(labels, list) or not labels:
            raise ValueError(f"{location}: labels must be a nonempty list")
        if any(not isinstance(label, str) for label in labels):
            raise ValueError(f"{location}: label IDs must be strings")
        label_set = set(labels)
        if len(labels) != len(label_set):
            raise ValueError(f"{location}: duplicate labels")
        if not label_set.issubset(label_id_set):
            raise ValueError(
                f"{location}: unknown labels {sorted(label_set - label_id_set)}"
            )
        if len(labels) > 1 and label_set & exclusive_ids:
            raise ValueError(
                f"{location}: exclusive labels cannot be combined with others: "
                f"{sorted(label_set & exclusive_ids)}"
            )
        if row["taxonomy_version"] != version:
            raise ValueError(f"{location}: taxonomy_version must be {version}")


def check_mappings(taxonomy: list[dict]) -> tuple[dict[str, str], dict[str, str], dict[str, str]]:
    """Validate short-text mapping tables against taxonomy."""
    label_ids = [item["id"] for item in taxonomy]
    family_mapping = json.loads(FAMILY_MAPPING_PATH.read_text(encoding="utf-8"))
    family_map = check_mapping(family_mapping, label_ids, TAXONOMY_VERSION, "family", "v1", FAMILY_MAPPING_PATH)

    go_mapping = json.loads(GO_MAPPING_PATH.read_text(encoding="utf-8"))
    go_map = check_mapping(go_mapping, label_ids, TAXONOMY_VERSION, "go", "v1", GO_MAPPING_PATH)
    go_ids = [item["id"] for item in read_jsonl(GO_TAXONOMY_PATH)]
    if go_mapping["target_labels"] != go_ids:
        raise ValueError(f"{GO_MAPPING_PATH}: target_labels must match {GO_TAXONOMY_PATH}")

    compact_mapping = json.loads(GO_COMPACT_MAPPING_PATH.read_text(encoding="utf-8"))
    compact_map = check_mapping(compact_mapping, label_ids, TAXONOMY_VERSION, "go-compact", "v1", GO_COMPACT_MAPPING_PATH)

    return family_map, go_map, compact_map


def current_annotations(dataset: str, prepared: list[dict], decisions: dict, version: str = TAXONOMY_VERSION) -> tuple[list[dict], dict]:
    """Select latest exact-text decisions from validated input for all readers."""
    active_ids = {row["source"]["record_id"] for row in prepared}
    annotated_ids = {rid for rid, _, ver in decisions if ver == version}
    historical_only = annotated_ids - active_ids
    aligned = []
    missing = []
    changed = []
    for row in prepared:
        record_id = row["source"]["record_id"]
        revisions = decisions.get(decision_key(row, version))
        if not revisions:
            (changed if record_id in annotated_ids else missing).append(record_id)
            continue
        aligned.append(revisions[-1])
    return aligned, {
        "dataset": dataset,
        "prepared_count": len(prepared),
        "annotations_count": len(aligned),
        "missing_ids": missing,
        "changed_ids": changed,
        "historical_absent_ids": len(historical_only),
    }


def load_current_annotations(dataset: str, prepared: Path, annotations: Path) -> tuple[list[dict], dict]:
    """Read, validate and select the current fine annotations, without writing."""
    taxonomy = load_annotation_taxonomy(TAXONOMY_VERSION)
    rows = read_prepared(prepared, dataset)
    decisions = read_decisions(annotations, dataset) if annotations.exists() else {}
    check_labels([row for (_, _, ver), revs in decisions.items() if ver == TAXONOMY_VERSION for row in revs], taxonomy, annotations)
    return current_annotations(dataset, rows, decisions)


def inspect_dataset(dataset: str, sources_dir: Path = SOURCES) -> dict:
    """Full acceptance check, including training mappings."""
    aligned, report = load_current_annotations(dataset, prepared_path(dataset, sources_dir), decision_path(dataset, sources_dir))
    family_map, go_map, compact_map = check_mappings(load_annotation_taxonomy(TAXONOMY_VERSION))
    return {
        **report,
        "distinct_fine_labels": len({label for row in aligned for label in row["labels"]}),
        "family_mappable": sum(set(row["labels"]).issubset(family_map) for row in aligned),
        "go_mappable": sum(set(row["labels"]).issubset(go_map) for row in aligned),
        "go_compact_mappable": sum(set(row["labels"]).issubset(compact_map) for row in aligned),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset", help="Dataset name under data/sources/")
    parser.add_argument("--record-id", help="Inspect one record's prepared text and annotation decision")
    args = parser.parse_args()

    if not re.fullmatch(r"[A-Za-z0-9_-]+", args.dataset):
        parser.error(f"Invalid dataset name: {args.dataset}")

    if args.record_id:
        prep_p = prepared_path(args.dataset)
        dec_p = decision_path(args.dataset)
        prepared_rows = {r["source"]["record_id"]: r for r in read_prepared(prep_p, args.dataset)}
        decisions = read_decisions(dec_p, args.dataset) if dec_p.exists() else {}
        if args.record_id not in prepared_rows:
            raise KeyError(f"{args.record_id}: not found in {prep_p}")
        revisions = decisions.get(decision_key(prepared_rows[args.record_id], TAXONOMY_VERSION), [])
        result = {
            "prepared": prepared_rows[args.record_id],
            "decision": revisions[-1] if revisions else None,
            "revisions_count": len(revisions),
        }
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return

    print(f"Inspecting annotations for {args.dataset}...")
    report = inspect_dataset(args.dataset)
    total = report["prepared_count"]
    valid = report["annotations_count"]
    print(f"Prepared records:    {total}")
    print(f"Valid annotations:   {valid} ({valid / total:.1%})")
    if report["missing_ids"]:
        print(f"Missing annotations: {len(report['missing_ids'])} (e.g. {report['missing_ids'][:5]})")
    if report["changed_ids"]:
        print(f"Changed text IDs:    {len(report['changed_ids'])} (e.g. {report['changed_ids'][:5]})")
    if report["historical_absent_ids"]:
        print(f"Historical absent:   {report['historical_absent_ids']} (IDs in annotations but removed from prepared)")
    print(f"Distinct labels:     {report['distinct_fine_labels']} / 58")
    print(f"Family mapping:      {report['family_mappable']} / {valid} mappable ({report['family_mappable'] / valid if valid else 0:.1%})")
    print(f"GoEmotions mapping:  {report['go_mappable']} / {valid} mappable ({report['go_mappable'] / valid if valid else 0:.1%})")
    print(f"Go-compact mapping:  {report['go_compact_mappable']} / {valid} mappable ({report['go_compact_mappable'] / valid if valid else 0:.1%})")
    if not report["missing_ids"] and not report["changed_ids"]:
        print("\nAll annotations validated successfully and 100% aligned with prepared texts!")


if __name__ == "__main__":
    main()
