"""Join current prepared short texts with saved source annotation decisions."""

import argparse
import json
from pathlib import Path

from data.short_text.annotation_inspect import (
    OUTPUT_FIELDS,
    TAXONOMY_VERSION,
    decision_key,
    decision_path,
    inspect_dataset,
    read_decisions,
    read_prepared,
)

from .common import (
    DATA_SOURCES_DIR,
    FULL_PATH,
)


def merge_annotations(
    sources: Path = DATA_SOURCES_DIR,
    output: Path = FULL_PATH,
    skip_unresolved: bool = False,
) -> int:
    inputs = sorted(sources.glob("*/short_text/prepared.jsonl"))
    if not inputs:
        raise FileNotFoundError(f"No prepared short-text data under {sources}")

    records_by_text = {}
    duplicates = []
    missing = []
    changed = []
    removed = 0
    for prepared_path in inputs:
        dataset = prepared_path.parent.parent.name
        prepared = read_prepared(prepared_path, dataset)
        path = decision_path(dataset, sources)
        if not path.exists():
            if not skip_unresolved:
                raise FileNotFoundError(
                    f"{dataset}: annotation decisions missing: {path}"
                )
            missing.extend(
                f"{dataset}/{row['source']['record_id']}" for row in prepared
            )
            continue
        report = inspect_dataset(dataset, sources)
        if (report["missing_ids"] or report["changed_ids"]) and not skip_unresolved:
            raise ValueError(
                f"{dataset}: unaligned annotations ({len(report['missing_ids'])} missing, {len(report['changed_ids'])} changed text); "
                f"run `uv run python -m data.short_text.annotation_inspect {dataset}` or use --skip-unresolved"
            )

        decisions = read_decisions(path, dataset)
        changed_ids = set(report["changed_ids"])
        active_ids = {row["source"]["record_id"] for row in prepared}
        removed += len(
            {
                record_id
                for record_id, _, version in decisions
                if version == TAXONOMY_VERSION
            }
            - active_ids
        )
        for row in prepared:
            record_id = row["source"]["record_id"]
            revisions = decisions.get(decision_key(row, TAXONOMY_VERSION))
            if not revisions:
                (changed if record_id in changed_ids else missing).append(f"{dataset}/{record_id}")
                continue
            decision = revisions[-1]
            text = row["text"]
            merged = {field: row[field] for field in ("text", "source")}
            merged.update(
                {
                    field: decision[field]
                    for field in OUTPUT_FIELDS
                    if field not in ("text", "source")
                }
            )
            if "source_split" in row:
                merged["source_split"] = row["source_split"]
            for field in ("evidence", "recorded_at", "change_reason"):
                if field in decision:
                    merged[field] = decision[field]

            if text not in records_by_text:
                records_by_text[text] = merged
            else:
                existing = records_by_text[text]
                existing_id = (
                    f"{existing['source']['dataset']}/{existing['source']['record_id']}"
                )
                current_id = f"{dataset}/{record_id}"
                # Strategy A: Prioritize verified records over unverified; otherwise keep first seen.
                if merged.get("verified", False) and not existing.get("verified", False):
                    records_by_text[text] = merged
                    duplicates.append(
                        f"{current_id} (verified=True, replaced {existing_id})"
                    )
                else:
                    duplicates.append(
                        f"{current_id} (skipped duplicate, kept {existing_id})"
                    )

    records = list(records_by_text.values())

    if duplicates:
        summary = f"{len(duplicates)} duplicate text records across sources"
        examples = f"; e.g. {duplicates[:5]}"
        print(f"Deduplicated cross-source duplicates: {summary}{examples}")

    if missing or changed:
        summary = f"{len(missing)} missing, {len(changed)} changed text"
        examples = f"; missing e.g. {missing[:5]}; changed e.g. {changed[:5]}"
        print(f"Skipped unresolved annotations: {summary}{examples}")
    if not records:
        raise ValueError(f"No current annotated records under {sources}")
    content = "".join(
        json.dumps(record, ensure_ascii=False, separators=(",", ":")) + "\n"
        for record in records
    )
    output.parent.mkdir(parents=True, exist_ok=True)
    if not output.exists() or output.read_text(encoding="utf-8") != content:
        output.write_text(content, encoding="utf-8")
    print(
        f"Current annotations: {len(records)}; historical IDs absent from prepared: {removed}"
    )
    return len(records)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--sources",
        type=Path,
        default=DATA_SOURCES_DIR,
        help="Root directory containing data sources",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=FULL_PATH,
        help="Output canonical merged JSONL",
    )
    parser.add_argument(
        "--skip-unresolved",
        action="store_true",
        help="Exclude missing or changed annotations from this merge",
    )
    args = parser.parse_args()

    count = merge_annotations(args.sources, args.output, args.skip_unresolved)
    print(f"Merged {count} records into {args.output}")


if __name__ == "__main__":
    main()
