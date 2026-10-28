"""Join synthetic short-text candidates with saved F/G/T decisions."""

import json

from data.common.scope_decisions import read_decisions

from .classify_scope import expected_scope
from .extract import SOURCE, load_candidates

OUTPUT = SOURCE / "prepared" / "short-text.jsonl"
DECISIONS = SOURCE / "scope-decisions" / "short-text.jsonl"


def main() -> None:
    candidates = load_candidates()
    decisions = read_decisions(DECISIONS, candidates, complete=True)
    for candidate in candidates:
        record_id = candidate["source"]["record_id"]
        if decisions[record_id]["scope"] != expected_scope(candidate):
            raise ValueError(f"Saved scope differs from blueprint for {record_id}")
    rows = [
        {
            "text": candidate["text"],
            "source": candidate["source"],
            "scope": decisions[candidate["source"]["record_id"]]["scope"],
        }
        for candidate in candidates
    ]
    content = "".join(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n" for row in rows)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    if not OUTPUT.exists() or OUTPUT.read_text(encoding="utf-8") != content:
        OUTPUT.write_text(content, encoding="utf-8")
    print(f"Prepared {len(rows)} records in {OUTPUT}")


if __name__ == "__main__":
    main()
