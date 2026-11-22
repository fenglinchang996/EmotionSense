import argparse
import json
from hashlib import sha256
from pathlib import Path

from data.annotation.annotate import ROOT, task_directory
from data.annotation.labels import (
    load_taxonomy,
    map_original_labels,
    merge_labels,
    validate_labels,
    validate_mapping,
)


def integrate_record(record, candidate, source_mapping, exclusive, *, llm_only=False):
    if candidate is not None:
        if (record["source"], record["kind"]) != (
            candidate["source"], candidate["kind"]
        ):
            raise ValueError(f"Candidate source or kind mismatch: {record['source']}")
        if len(record["units"]) != len(candidate["units"]):
            raise ValueError(f"Candidate unit count mismatch: {record['source']}")

    units = []
    for index, unit in enumerate(record["units"]):
        original = unit.get("original_labels", [])
        labels = [] if llm_only else map_original_labels(original, source_mapping)
        merged = {**unit, "original_labels": original}

        if candidate is not None:
            answer = candidate["units"][index]
            if (unit["text"], unit["speaker_id"]) != (
                answer["text"], answer["speaker_id"]
            ):
                raise ValueError(
                    f"Candidate text or speaker mismatch: {record['source']} unit {index}"
                )
            llm_labels = answer["llm_labels"]
            labels = (
                merge_labels(labels, llm_labels)
                if original and not llm_only
                else llm_labels
            )
            merged.update(
                llm_labels=llm_labels, llm_evidence=answer["llm_evidence"]
            )

        validate_labels(labels, exclusive, f"{record['source']} unit {index}")
        units.append({**merged, "labels": labels})

    row = {**record, "units": units, "verified": False}
    if candidate is not None:
        row.update(
            llm_labeler=candidate["labeler"],
            recorded_at=candidate["recorded_at"],
        )
    return row


def integrate(
    dataset: str,
    run_name: str | None,
    *,
    taxonomy_version: str | None = None,
    llm_only: bool = False,
) -> Path:
    if llm_only and run_name is None:
        raise ValueError("llm_only requires a run")

    task_dir = task_directory(dataset)
    prepared = (task_dir / "prepared.jsonl").read_bytes()
    records = [json.loads(line) for line in prepared.splitlines()]

    if run_name is None:
        taxonomy_version = taxonomy_version or "fine"
        taxonomy = load_taxonomy(ROOT / "taxonomy" / f"taxonomy-{taxonomy_version}.jsonl")
        candidates = [None] * len(records)
    else:
        run_dir = task_dir / "annotation_runs" / run_name
        config = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))
        if taxonomy_version is not None and taxonomy_version != config["taxonomy_version"]:
            raise ValueError(
                f"Requested taxonomy {taxonomy_version} does not match the run's {config['taxonomy_version']}"
            )
        if sha256(prepared).hexdigest() != config["prepared_sha256"]:
            raise ValueError("prepared.jsonl has changed since the run was created")
        taxonomy_version = config["taxonomy_version"]
        taxonomy = json.loads((run_dir / "taxonomy.json").read_text(encoding="utf-8"))
        current_taxonomy = load_taxonomy(
            ROOT / "taxonomy" / f"taxonomy-{taxonomy_version}.jsonl"
        )
        current_ids = {label["id"] for label in current_taxonomy}
        run_ids = {label["id"] for label in taxonomy}
        if current_ids != run_ids:
            raise ValueError(
                f"Taxonomy label mismatch: added in the current taxonomy {sorted(current_ids - run_ids)}; "
                f"missing from the current taxonomy {sorted(run_ids - current_ids)}"
            )
        selected_records = []
        candidates = []
        records_by_source = {
            (record["source"]["dataset"], record["source"]["record_id"]): record
            for record in records
        }
        for name in config["batches"]:
            path = run_dir / name / "candidate.jsonl"
            if not path.is_file():
                continue
            batch_records = json.loads(
                (run_dir / name / "input.json").read_text(encoding="utf-8")
            )
            for record in batch_records:
                source = record["source"]
                key = (source["dataset"], source["record_id"])
                if records_by_source.get(key) != record:
                    raise ValueError(f"Batch input does not match prepared: {name} {source}")
            with path.open(encoding="utf-8") as file:
                batch_candidates = [json.loads(line) for line in file]
            if len(batch_candidates) != len(batch_records):
                raise ValueError(f"Candidate record count mismatch: {name}")
            selected_records.extend(batch_records)
            candidates.extend(batch_candidates)
        if not candidates:
            raise ValueError("No completed candidate batches")
        records = selected_records

    source_mapping = {}
    if not llm_only and any(
        unit.get("original_labels") for r in records for unit in r["units"]
    ):
        source_mapping = json.loads(
            (task_dir / "label_mapping.json").read_text(encoding="utf-8")
        )
        validate_mapping(records, source_mapping, taxonomy)
    exclusive = {label["id"] for label in taxonomy if label.get("exclusive")}

    output = task_dir / "annotations.jsonl"
    temp = output.with_suffix(".jsonl.tmp")
    with temp.open("w", encoding="utf-8") as file:
        for record, candidate in zip(records, candidates, strict=True):
            if candidate is not None and candidate["taxonomy_version"] != taxonomy_version:
                raise ValueError(f"Candidate taxonomy does not match the run: {record['source']}")
            row = integrate_record(
                record, candidate, source_mapping, exclusive, llm_only=llm_only
            )
            row["taxonomy_version"] = taxonomy_version
            if run_name is not None:
                row["run_id"] = run_name
            file.write(
                json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n"
            )
    temp.replace(output)
    return output


def main() -> None:
    parser = argparse.ArgumentParser(description="Integrate long-text annotations")
    parser.add_argument("dataset")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--source-only", action="store_true", help="Use only source labels")
    mode.add_argument("--run", metavar="RUN_NAME", help="Use LLM candidates from the specified run")
    parser.add_argument(
        "--llm-only", action="store_true", help="Use only LLM labels with --run"
    )
    parser.add_argument(
        "--taxonomy-version",
        help="Taxonomy for source-only mode (default: fine); checks the run version in LLM mode",
    )
    args = parser.parse_args()
    if args.llm_only and args.run is None:
        parser.error("--llm-only requires --run")
    print(
        integrate(
            args.dataset,
            args.run,
            taxonomy_version=args.taxonomy_version,
            llm_only=args.llm_only,
        )
    )


if __name__ == "__main__":
    main()
