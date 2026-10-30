"""Validate, inspect, and summarize source short-text annotations against prepared texts and taxonomy."""

import argparse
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
OPTIONAL_FIELDS = {"evidence", "source_split"}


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


def read_decisions(path: Path, dataset: str) -> dict[tuple[str, str], list[dict]]:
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
            text, record_id = validate(row, dataset, location)
            key = (record_id, row["taxonomy_version"])
            revisions = decisions.setdefault(key, [])
            if revisions and revisions[-1]["text"] == text:
                raise ValueError(f"{location}: repeated decision for unchanged text and taxonomy")
            revisions.append(row)
    if not decisions:
        raise ValueError(f"{path}: no annotation decisions")
    return decisions


def check_labels(rows: list[dict], taxonomy: list[dict], path: Path) -> None:
    """Check that every annotation uses valid taxonomy labels."""
    label_id_set = {item["id"] for item in taxonomy}
    for item in taxonomy:
        kind = item.get("label_kind")
        if not isinstance(kind, str) or kind not in LABEL_KINDS:
            raise ValueError(
                f"{TAXONOMY_PATH}: {item['id']}: label_kind must be one of {sorted(LABEL_KINDS)}"
            )
        if "auxiliary_kind" in item:
            raise ValueError(
                f"{TAXONOMY_PATH}: {item['id']}: auxiliary_kind is not supported; use label_kind"
            )
        if "exclusive" in item and not isinstance(item["exclusive"], bool):
            raise ValueError(f"{TAXONOMY_PATH}: {item['id']}: exclusive must be a boolean")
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
        if row["taxonomy_version"] != TAXONOMY_VERSION:
            raise ValueError(f"{location}: taxonomy_version must be {TAXONOMY_VERSION}")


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


def inspect_dataset(dataset: str, sources_dir: Path = SOURCES) -> dict:
    """Full acceptance check for a source dataset's prepared texts and annotation decisions."""
    prep_p = prepared_path(dataset, sources_dir)
    dec_p = decision_path(dataset, sources_dir)

    if not prep_p.exists():
        raise FileNotFoundError(f"Prepared texts missing for {dataset}: {prep_p}")
    if not dec_p.exists():
        raise FileNotFoundError(f"Annotations missing for {dataset}: {dec_p}")

    taxonomy = read_jsonl(TAXONOMY_PATH)
    family_map, go_map, compact_map = check_mappings(taxonomy)

    prepared = read_prepared(prep_p, dataset)
    decisions = read_decisions(dec_p, dataset)

    # Validate labels against taxonomy
    decision_rows = [revs[-1] for revs in decisions.values()]
    check_labels(decision_rows, taxonomy, dec_p)

    active_ids = {row["source"]["record_id"] for row in prepared}
    historical_only = {rid for rid, ver in decisions if ver == TAXONOMY_VERSION} - active_ids

    missing = []
    changed = []
    family_mappable = 0
    go_mappable = 0
    compact_mappable = 0
    distinct_labels = set()

    for row in prepared:
        record_id = row["source"]["record_id"]
        revisions = decisions.get((record_id, TAXONOMY_VERSION))
        if not revisions:
            missing.append(record_id)
            continue
        decision = revisions[-1]
        if decision["text"] != row["text"]:
            changed.append(record_id)
            continue

        labels = decision["labels"]
        distinct_labels.update(labels)
        if set(labels).issubset(family_map):
            family_mappable += 1
        if set(labels).issubset(go_map):
            go_mappable += 1
        if set(labels).issubset(compact_map):
            compact_mappable += 1

    return {
        "dataset": dataset,
        "prepared_count": len(prepared),
        "annotations_count": len(prepared) - len(missing) - len(changed),
        "missing_ids": missing,
        "changed_ids": changed,
        "historical_absent_ids": len(historical_only),
        "distinct_fine_labels": len(distinct_labels),
        "family_mappable": family_mappable,
        "go_mappable": go_mappable,
        "go_compact_mappable": compact_mappable,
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
        decisions = read_decisions(dec_p, args.dataset)
        if args.record_id not in prepared_rows:
            raise KeyError(f"{args.record_id}: not found in {prep_p}")
        revisions = decisions.get((args.record_id, TAXONOMY_VERSION), [])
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
