"""Join extracted Chinese EmoBank candidates with saved F/G/T decisions."""

import json

from data.common.scope_decisions import read_decisions

from .extract import SOURCE, load_candidates

OUTPUT = SOURCE / "prepared" / "short-text.jsonl"
DECISIONS = SOURCE / "scope-decisions" / "short-text.jsonl"


def main() -> None:
    candidates = load_candidates()
    decisions = read_decisions(DECISIONS, candidates, complete=True)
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
