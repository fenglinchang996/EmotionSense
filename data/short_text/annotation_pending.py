"""Select short texts before annotation; never call a model or save decisions."""

import argparse
import json
import os
from pathlib import Path
import re
import tempfile

from .annotation_inspect import (
    TAXONOMY_VERSION,
    check_labels,
    decision_key,
    decision_path,
    load_annotation_taxonomy,
    prepared_path,
    read_decisions,
    read_prepared,
    validate,
)


def collect_pending(
    dataset: str,
    prepared: Path,
    decisions_path: Path,
    output: Path,
    *,
    taxonomy_version: str = TAXONOMY_VERSION,
    taxonomy_path: Path | None = None,
    labeler: dict | None = None,
    force: bool = False,
) -> dict[str, int]:
    """Without labeler select gaps; with labeler also select changed producers.

    Verified same-text decisions are always protected, even with force. The
    output contains prepared rows only, so it can be read without old answers.
    """
    if output.resolve() in {prepared.resolve(), decisions_path.resolve()}:
        raise ValueError("Output must differ from prepared and decisions files")
    taxonomy = load_annotation_taxonomy(taxonomy_version, taxonomy_path)
    if force and labeler is None:
        raise ValueError("force requires a target labeler")
    if labeler is not None:
        validate({"text": "validation", "source": {"dataset": dataset, "record_id": "validation"},
                  "labels": ["neutral"], "taxonomy_version": taxonomy_version, "verified": False,
                  "labeler": labeler, "evidence": "validation"}, dataset, "target labeler")
    rows = read_prepared(prepared, dataset)
    decisions = read_decisions(decisions_path, dataset) if decisions_path.exists() else {}
    check_labels([row for (_, _, ver), revs in decisions.items() if ver == taxonomy_version for row in revs], taxonomy, decisions_path, taxonomy_version)
    annotated_ids = {rid for rid, _, ver in decisions if ver == taxonomy_version}
    report = dict(total=len(rows), new=0, changed=0, relabel=0, same_labeler=0, verified=0, covered=0)
    pending = []
    for row in rows:
        revisions = decisions.get(decision_key(row, taxonomy_version))
        if not revisions:
            report["changed" if row["source"]["record_id"] in annotated_ids else "new"] += 1
        elif labeler is None:
            report["covered"] += 1
            continue
        elif revisions[-1]["verified"]:
            report["verified"] += 1
            continue
        elif not force and revisions[-1]["labeler"] == labeler:
            report["same_labeler"] += 1
            continue
        else:
            report["relabel"] += 1
        pending.append(row)
    content = "".join(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n" for row in pending)
    output.parent.mkdir(parents=True, exist_ok=True)
    if not output.exists() or output.read_text(encoding="utf-8") != content:
        temporary = None
        try:
            with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=output.parent, prefix=".pending-", suffix=".jsonl.part", delete=False) as stream:
                temporary = Path(stream.name)
                stream.write(content)
            os.replace(temporary, output)
        finally:
            if temporary is not None:
                temporary.unlink(missing_ok=True)
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset")
    parser.add_argument("--prepared", type=Path)
    parser.add_argument("--decisions", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--taxonomy-version", required=True)
    parser.add_argument("--taxonomy", type=Path, help="Label definitions; required for a non-default taxonomy version")
    parser.add_argument("--model", help="Target LLM model; omit to select only missing decisions")
    parser.add_argument("--reasoning", help="Target reasoning setting; omit for null")
    parser.add_argument("--force", action="store_true", help="Re-annotate unverified texts even with the same labeler")
    args = parser.parse_args()
    if not re.fullmatch(r"[A-Za-z0-9_-]+", args.dataset):
        parser.error("Invalid dataset name")
    if (args.reasoning is not None or args.force) and args.model is None:
        parser.error("--reasoning / --force requires --model")
    labeler = {"kind": "llm", "model": args.model, "reasoning": args.reasoning} if args.model is not None else None
    try:
        report = collect_pending(args.dataset, args.prepared or prepared_path(args.dataset),
                                 args.decisions or decision_path(args.dataset), args.output,
                                 taxonomy_version=args.taxonomy_version, taxonomy_path=args.taxonomy, labeler=labeler, force=args.force)
    except (OSError, ValueError, TypeError) as error:
        parser.exit(1, f"Error: {error}\n")
    print(json.dumps(report, ensure_ascii=False))


if __name__ == "__main__":
    main()
