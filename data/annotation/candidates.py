import json
from datetime import UTC, datetime
from pathlib import Path


def write_batch_candidates(
    batch_dir: Path,
    records: list[dict],
    result: dict,
    *,
    runner: str,
    model: str,
    reasoning: str,
    taxonomy_version: str,
) -> None:
    path = batch_dir / "candidate.jsonl"
    temp_path = path.with_suffix(".tmp")
    recorded_at = datetime.now(UTC).isoformat().replace("+00:00", "Z")
    labeler = {
        "kind": "llm",
        "runner": runner,
        "model": model,
        "reasoning": reasoning,
    }

    with temp_path.open("w", encoding="utf-8") as file:
        for record, answer in zip(records, result["records"], strict=True):
            candidate = {
                "source": record["source"],
                "kind": record["kind"],
                "units": [
                    {
                        "text": unit["text"],
                        "speaker_id": unit["speaker_id"],
                        "llm_labels": decision["labels"],
                        "llm_evidence": decision["evidence"],
                    }
                    for unit, decision in zip(
                        record["units"], answer["decisions"], strict=True
                    )
                ],
                "taxonomy_version": taxonomy_version,
                "labeler": labeler,
                "verified": False,
                "recorded_at": recorded_at,
            }
            file.write(
                json.dumps(candidate, ensure_ascii=False, separators=(",", ":")) + "\n"
            )

    temp_path.replace(path)
