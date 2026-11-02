"""Import DailyDialog source labels as complete fine annotation candidate batches."""

import json
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path

from data.long_text.integrate_annotations import (
    read_candidates,
    read_jsonl,
    snapshot_key,
    write_jsonl,
)

from .prepare import CANDIDATES, TASK_DIR, load_candidates
from .prepare import OUTPUT as PREPARED

OUTPUT = TASK_DIR / "annotations_candidate"
LABEL_MAP = {
    "no emotion": "neutral",
    "anger": "anger",
    "disgust": "disgust",
    "fear": "fear",
    "happiness": "joy",
    "sadness": "sadness",
    "surprise": "surprise",
}
LABELER = {"kind": "human", "model": None, "reasoning": None}
REASON = "匯入 DailyDialog 原始人工情緒標註並對應為 fine"


def signature(row: dict) -> str:
    # Review and save metadata do not turn the same source answers into new work.
    return json.dumps(
        [snapshot_key(row), row["taxonomy_version"], row["labeler"], row["decisions"]],
        sort_keys=True,
    )


def import_annotations(
    prepared: Path = PREPARED, candidates: Path = CANDIDATES, output: Path = OUTPUT
) -> dict:
    originals = {row["source"]["record_id"]: row for row in load_candidates(candidates)}
    history = list(read_candidates(output))
    existing = {signature(row) for row, _ in history}
    stamp = max(
        [datetime.now(timezone.utc)]
        + [time + timedelta(microseconds=1) for _, time in history]
    )
    rows, additions, seen, counts = read_jsonl(prepared), [], set(), Counter()
    if not rows:
        raise ValueError("Prepared data is empty")
    for row in rows:
        record_id = row["source"]["record_id"]
        if record_id in seen:
            raise ValueError(f"{record_id}: duplicate prepared record")
        seen.add(record_id)
        candidate = originals.get(record_id)
        if candidate is None:
            raise ValueError(f"{record_id}: missing candidate")
        expected = {
            **candidate,
            "units": [
                {"text": u["text"], "speaker_id": u["speaker_id"]}
                for u in candidate["units"]
            ],
        }
        if row != expected:
            raise ValueError(
                f"{record_id}: prepared differs from candidate snapshot or split"
            )
        decisions = [
            {"unit_index": i, "labels": [LABEL_MAP[u["emotion"]]]}
            for i, u in enumerate(candidate["units"])
        ]
        annotation = {
            **{k: row[k] for k in ("source", "kind", "units")},
            "taxonomy_version": "fine",
            "labeler": LABELER,
            "verified": False,
            "recorded_at": stamp.isoformat(timespec="microseconds").replace(
                "+00:00", "Z"
            ),
            "change_reason": REASON,
            "decisions": decisions,
        }
        counts.update(d["labels"][0] for d in decisions)
        if signature(annotation) not in existing:
            additions.append(annotation)
    if additions:
        path = output / (stamp.strftime("%Y%m%d-%H%M%S-%f") + "-original.jsonl")
        write_jsonl(path, additions)
    return {
        "records": len(rows),
        "units": sum(counts.values()),
        "added_records": len(additions),
        "unchanged_records": len(rows) - len(additions),
        "labels": dict(counts),
    }


if __name__ == "__main__":
    print(json.dumps(import_annotations(), ensure_ascii=False, indent=2))
