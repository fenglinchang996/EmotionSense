"""Validate and save a short-text annotation batch, preserving decision history."""

import argparse
from datetime import datetime, timedelta, timezone
import fcntl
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
    parse_recorded_at,
    prepared_path,
    read_decisions,
    read_jsonl,
    read_prepared,
    same_decision,
    validate,
)


def save_decisions(
    dataset: str,
    rows: list[dict],
    prepared: Path,
    output: Path,
    *,
    mode: str = "add",
    change_reason: str | None = None,
    taxonomy_version: str = TAXONOMY_VERSION,
    taxonomy_path: Path | None = None,
) -> tuple[int, int]:
    """Save all validated additions atomically; return (added, unchanged).

    add accepts new text groups. revise also accepts changed same-text decisions;
    confirm only changes verified to true on an existing decision.
    """
    if mode not in {"add", "revise", "confirm"}:
        raise ValueError(f"Unknown decision mode: {mode}")
    if prepared.resolve() == output.resolve():
        raise ValueError("Annotations output must differ from prepared input")
    if not rows:
        raise ValueError("Annotation batch is empty")
    if change_reason is not None and (not isinstance(change_reason, str) or not change_reason.strip()):
        raise ValueError("change_reason must be a nonempty string")
    taxonomy = load_annotation_taxonomy(taxonomy_version, taxonomy_path)
    # Caller timestamps are never used, including when a previous row is copied.
    rows = [{k: v for k, v in row.items() if k != "recorded_at"} if isinstance(row, dict) else row for row in rows]

    # Validate the whole batch before creating or changing the formal file.
    seen = set()
    for number, row in enumerate(rows, 1):
        location = f"batch:{number}"
        _, record_id = validate(row, dataset, location)
        if "source_split" in row:
            raise ValueError(f"{location}: source_split belongs in prepared, not annotations")
        if record_id in seen:
            raise ValueError(f"{location}: duplicate record_id {record_id}")
        seen.add(record_id)
    check_labels(rows, taxonomy, Path("batch"), taxonomy_version)

    output.parent.mkdir(parents=True, exist_ok=True)
    # Keep the lock separate from the atomically replaced file.
    with (output.parent / ".batch-commit.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        prepared_bytes = prepared.read_bytes()
        current = {row["source"]["record_id"]: row for row in read_prepared(prepared, dataset)}
        decisions = read_decisions(output, dataset) if output.exists() else {}
        check_labels([row for (_, _, ver), revs in decisions.items() if ver == taxonomy_version for row in revs], taxonomy, output, taxonomy_version)
        additions = []
        unchanged = 0
        conflicts = []
        for row in rows:
            record_id = row["source"]["record_id"]
            if record_id not in current:
                raise ValueError(f"{record_id}: not present in current prepared data")
            if row["text"] != current[record_id]["text"]:
                raise ValueError(f"{record_id}: batch text differs from current prepared text; re-annotate")
            revisions = decisions.get(decision_key(row, taxonomy_version), [])
            previous = revisions[-1] if revisions else None
            if mode == "confirm" and previous is None:
                raise ValueError(f"{record_id}: {mode} requires an existing decision for the same text")
            if mode == "confirm":
                confirmed = {**previous, "verified": True}
                if not same_decision(confirmed, row):
                    raise ValueError(f"{record_id}: confirmation may only set verified=true; preserve labeler and answer")
            if previous is not None and same_decision(previous, row):
                unchanged += 1
                continue
            if previous is not None and mode == "add":
                conflicts.append(record_id)
                continue
            if previous is not None and previous["verified"] and not row["verified"]:
                raise ValueError(f"{record_id}: revising a verified decision requires human confirmation")
            if previous is not None and change_reason is None:
                raise ValueError(f"{record_id}: revision/confirmation requires change_reason via --change-reason; saved row metadata is not a new reason")
            reason = change_reason or row.get("change_reason") or "新增標註決策"
            timestamp = datetime.now(timezone.utc)
            if previous is not None and "recorded_at" in previous:
                timestamp = max(timestamp, parse_recorded_at(previous["recorded_at"]) + timedelta(microseconds=1))
            additions.append({**row, "recorded_at": timestamp.isoformat(timespec="microseconds").replace("+00:00", "Z"), "change_reason": reason})
        if conflicts:
            raise ValueError(
                f"Conflicting existing decisions ({len(conflicts)}): {conflicts[:10]}; "
                "nothing saved. Keep existing decisions or explicitly use --revise / --confirm."
            )
        if not additions:
            return 0, unchanged

        original = output.read_bytes() if output.exists() else b""
        separator = b"\n" if original and not original.endswith(b"\n") else b""
        appended = "".join(
            json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n"
            for row in additions
        ).encode("utf-8")
        temporary = None
        try:
            with tempfile.NamedTemporaryFile(dir=output.parent, prefix=".annotations-", suffix=".jsonl.part", delete=False) as stream:
                temporary = Path(stream.name)
                stream.write(original + separator + appended)
                stream.flush()
                os.fsync(stream.fileno())
            if output.exists():
                temporary.chmod(output.stat().st_mode & 0o777)
            if prepared.read_bytes() != prepared_bytes:
                raise ValueError("Prepared data changed during import; nothing saved. Recheck the batch.")
            os.replace(temporary, output)
        finally:
            if temporary is not None:
                temporary.unlink(missing_ok=True)
        return len(additions), unchanged


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset", help="Source directory name")
    parser.add_argument("batch", type=Path, help="JSONL decisions including the original text seen during annotation")
    parser.add_argument("--prepared", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--change-reason", help="Explicit reason for this batch; required when revising or confirming a decision")
    parser.add_argument("--taxonomy-version", default=TAXONOMY_VERSION)
    parser.add_argument("--taxonomy", type=Path, help="Label definitions; required for a non-default taxonomy version")
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--revise", dest="mode", action="store_const", const="revise", help="Explicitly revise same-text decisions")
    modes.add_argument("--confirm", dest="mode", action="store_const", const="confirm", help="Record human confirmation without changing the answer or labeler")
    parser.set_defaults(mode="add")
    args = parser.parse_args()
    if not re.fullmatch(r"[A-Za-z0-9_-]+", args.dataset):
        parser.error("Invalid dataset name")
    prepared = args.prepared or prepared_path(args.dataset)
    output = args.output or decision_path(args.dataset)
    if args.batch.resolve() in {prepared.resolve(), output.resolve()}:
        parser.error("Batch must differ from prepared and formal annotations")
    try:
        added, unchanged = save_decisions(args.dataset, read_jsonl(args.batch), prepared, output, mode=args.mode, change_reason=args.change_reason, taxonomy_version=args.taxonomy_version, taxonomy_path=args.taxonomy)
    except (OSError, ValueError, TypeError) as error:
        parser.exit(1, f"Error: {error}\n")
    print(f"Saved {added} decisions; {unchanged} unchanged -> {output}")


if __name__ == "__main__":
    main()
