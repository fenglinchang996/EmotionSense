"""Save the blueprint's rule-based F/G/T decisions by stable record Id."""

from data.common.scope_decisions import append_decisions, read_decisions

from .extract import SOURCE, load_candidates

DECISIONS = SOURCE / "scope-decisions" / "short-text.jsonl"
RULE_VERSION = "blueprint-rules-v1"


def expected_scope(row: dict) -> dict:
    return {
        **row["scope_input"],
        "classified_by": {field: "rule" for field in ("formats", "genres", "topics")},
    }


def main() -> None:
    candidates = load_candidates()
    decisions = read_decisions(DECISIONS, candidates)
    for row in candidates:
        record_id = row["source"]["record_id"]
        if record_id in decisions and decisions[record_id]["scope"] != expected_scope(row):
            raise ValueError(f"Saved scope differs from blueprint for {record_id}")
    done = set(decisions)
    pending = []
    for row in candidates:
        record_id = row["source"]["record_id"]
        if record_id in done:
            continue
        pending.append({
            "record_id": record_id,
            "input": row,
            "scope": expected_scope(row),
            "prompt_version": RULE_VERSION,
            "model": None,
        })
    if pending:
        append_decisions(DECISIONS, pending)
    print(f"Saved {len(done) + len(pending)} scope decisions; added {len(pending)} in {DECISIONS}")


if __name__ == "__main__":
    main()
