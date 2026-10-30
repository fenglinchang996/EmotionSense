"""Import GoEmotions official labels while preserving existing decisions.

Reads short_text/prepared.jsonl and maps official ratings into:
    data/sources/goemotions/short_text/annotations.jsonl

Resolves neutral conflict: when a comment has both neutral and specific emotions,
neutral is dropped to respect the project's exclusive taxonomy rule.
"""

import argparse
from pathlib import Path

from data.short_text.annotation_decisions import save_decisions
from data.short_text.annotation_inspect import decision_key, read_decisions, read_prepared, same_decision

from ..reader import load_splits

TASK_DIR = Path(__file__).resolve().parent
PREPARED_PATH = TASK_DIR / "prepared.jsonl"
OUTPUT = TASK_DIR / "annotations.jsonl"
TAXONOMY_VERSION = "fine"
SPLIT_ORDER = ("train", "dev", "test")


def import_official_labels(
    prepared_path: Path = PREPARED_PATH,
    output: Path = OUTPUT,
) -> tuple[int, int]:
    if not prepared_path.exists():
        raise FileNotFoundError(f"Prepared texts missing: {prepared_path}. Run prepare.py first.")

    raw_labels, splits = load_splits(*SPLIT_ORDER)
    label_map = dict(enumerate(raw_labels))

    # Index raw ratings by comment ID
    raw_by_id = {}
    for split in SPLIT_ORDER:
        for item in splits[split]:
            raw_by_id[item["id"]] = item

    # Read active prepared texts
    prepared_rows = read_prepared(prepared_path, "goemotions")
    decisions = read_decisions(output, "goemotions") if output.exists() else {}

    records = []
    neutral_resolved_count = 0
    pure_neutral_count = 0
    emotion_count = 0

    for row in prepared_rows:
        comment_id = row["source"]["record_id"]
        if comment_id not in raw_by_id:
            raise KeyError(f"Comment ID {comment_id} not found in raw splits")

        official = raw_by_id[comment_id]
        if row["text"] != official["text"]:
            raise ValueError(f"{comment_id}: prepared text differs from officially annotated text")
        label_indices = official["labels"]
        labels = [label_map[idx] for idx in label_indices]

        # Resolve neutral exclusivity: if neutral is combined with other emotions,
        # drop neutral and preserve the specific emotions.
        if "neutral" in labels and len(labels) > 1:
            labels = [label for label in labels if label != "neutral"]
            neutral_resolved_count += 1
        elif labels == ["neutral"]:
            pure_neutral_count += 1
        else:
            emotion_count += 1

        if not labels:
            raise ValueError(f"Record {comment_id} has empty labels after resolution")

        record = {
            "text": row["text"],
            "source": {
                "dataset": "goemotions",
                "record_id": comment_id,
            },
            "labels": labels,
            "taxonomy_version": TAXONOMY_VERSION,
            "verified": False,
            "labeler": {
                "kind": "human",
                "model": None,
                "reasoning": None,
            },
        }
        # Importing official labels cannot grant or revoke project review.
        revisions = decisions.get(decision_key(record, TAXONOMY_VERSION), [])
        if revisions and revisions[-1]["verified"] and same_decision(revisions[-1], {**record, "verified": True}):
            record["verified"] = True
        records.append(record)

    added, unchanged = save_decisions("goemotions", records, prepared_path, output, change_reason="匯入 GoEmotions 官方標籤")

    print(f"Imported {added} decisions; {unchanged} unchanged -> {output}")
    print(f"  Emotion-only: {emotion_count}")
    print(f"  Pure neutral: {pure_neutral_count}")
    print(f"  Neutral + emotion (neutral dropped): {neutral_resolved_count}")
    return added, unchanged


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--prepared",
        type=Path,
        default=PREPARED_PATH,
        help="Path to short_text/prepared.jsonl",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=OUTPUT,
        help="Path to short_text/annotations.jsonl",
    )
    args = parser.parse_args()
    try:
        import_official_labels(args.prepared, args.output)
    except (OSError, ValueError, TypeError) as error:
        parser.exit(1, f"Error: {error}\n")


if __name__ == "__main__":
    main()
