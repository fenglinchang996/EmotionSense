"""List PTT prepared texts that need a new emotion annotation.

Run from the project root: uv run python -m data.sources.ptt.annotation_pending
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

from data.common.annotation_inspect import TAXONOMY_VERSION, read_decisions, read_prepared


SOURCE = Path(__file__).resolve().parent
PREPARED = SOURCE / "prepared" / "short-text.jsonl"
DECISIONS = SOURCE / "annotations" / "short-text.jsonl"
OUTPUT = SOURCE / "annotations" / "annotation-pending.jsonl"


def collect_pending(prepared_path: Path, decisions_path: Path, output_path: Path) -> tuple[int, int, int]:
    prepared = read_prepared(prepared_path, "ptt")
    decisions = read_decisions(decisions_path, "ptt") if decisions_path.exists() else {}
    pending = []
    new = changed = 0
    for row in prepared:
        record_id = row["source"]["record_id"]
        revisions = decisions.get((record_id, TAXONOMY_VERSION))
        if not revisions:
            new += 1
        elif revisions[-1]["text"] != row["text"]:
            changed += 1
        else:
            continue
        pending.append(row)

    content = "".join(
        json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n"
        for row in pending
    )
    output_path.parent.mkdir(parents=True, exist_ok=True)
    if not output_path.exists() or output_path.read_text(encoding="utf-8") != content:
        temporary = output_path.with_suffix(output_path.suffix + ".part")
        try:
            temporary.write_text(content, encoding="utf-8")
            os.replace(temporary, output_path)
        finally:
            temporary.unlink(missing_ok=True)
    return len(prepared), new, changed


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prepared", type=Path, default=PREPARED)
    parser.add_argument("--decisions", type=Path, default=DECISIONS)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()
    if args.output in {args.prepared, args.decisions}:
        parser.error("Output must differ from prepared and decisions files")
    try:
        total, new, changed = collect_pending(args.prepared, args.decisions, args.output)
    except (OSError, ValueError) as error:
        parser.exit(1, f"Error: {error}\n")
    print(
        f"PTT annotation pending: {new} new IDs, {changed} changed texts "
        f"out of {total} prepared records -> {args.output}"
    )


if __name__ == "__main__":
    main()
