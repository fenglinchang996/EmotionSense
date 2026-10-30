"""Export the synthetic generation blueprint's F/G/T values separately by Id."""

import json
import os

from data.common.scope_decisions import validate_model_scope

from .extract import BATCHES_DIR, TASK_DIR, load_raw_batches

OUTPUT = TASK_DIR / "scope" / "short-text-scope.rule.jsonl"


def main() -> None:
    candidates = load_raw_batches()
    by_id = {row["source"]["record_id"]: row["text"] for row in candidates}
    rows = []
    seen = set()
    for path in sorted(BATCHES_DIR.glob("batch_*.jsonl")):
        with path.open(encoding="utf-8") as stream:
            for number, line in enumerate(stream, 1):
                if not line.strip():
                    continue
                location = f"{path}:{number}"
                entry = json.loads(line)
                record_id = entry["record_id"]
                if record_id in seen or record_id not in by_id or entry["text"].strip() != by_id[record_id]:
                    raise ValueError(f"{location}: duplicate Id or text differs from candidates")
                raw_scope = entry["scope"]
                scope = validate_model_scope(
                    {field: raw_scope[field] for field in ("formats", "genres", "topics")}, location
                )
                rows.append({"record_id": record_id, "scope": scope})
                seen.add(record_id)
    if seen != set(by_id):
        raise ValueError("Scope export does not cover every synthetic candidate")
    content = "".join(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n" for row in rows)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    if not OUTPUT.exists() or OUTPUT.read_text(encoding="utf-8") != content:
        temporary = OUTPUT.with_suffix(".jsonl.tmp")
        temporary.write_text(content, encoding="utf-8")
        os.replace(temporary, OUTPUT)
    print(f"Exported {len(rows)} scope rows to {OUTPUT}")


if __name__ == "__main__":
    main()
