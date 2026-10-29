"""Export GoEmotions official labels as EmotionSense short-text annotations.

Reads prepared/short-text.jsonl and maps official ratings into:
    data/sources/goemotions/annotations/short-text.jsonl

Resolves neutral conflict: when a comment has both neutral and specific emotions,
neutral is dropped to respect the project's exclusive taxonomy rule.
"""

import argparse
import json
from pathlib import Path

from .reader import load_splits

SOURCE = Path(__file__).resolve().parent
PREPARED_PATH = SOURCE / "prepared" / "short-text.jsonl"
OUTPUT = SOURCE / "annotations" / "short-text.jsonl"
TAXONOMY_VERSION = "fine"
SPLIT_ORDER = ("train", "dev", "test")


def export_annotations(
    prepared_path: Path = PREPARED_PATH,
    output: Path = OUTPUT,
) -> list[dict]:
    if not prepared_path.exists():
        raise FileNotFoundError(f"Prepared texts missing: {prepared_path}. Run prepare.py first.")

    raw_labels, splits = load_splits(*SPLIT_ORDER)
    label_map = dict(enumerate(raw_labels))

    # Index raw ratings by comment ID
    raw_by_id = {}
    for split in SPLIT_ORDER:
        for item in splits[split]:
            raw_by_id[item["id"]] = item["labels"]

    # Read active prepared texts
    prepared_rows = [
        json.loads(line)
        for line in prepared_path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]

    records = []
    neutral_resolved_count = 0
    pure_neutral_count = 0
    emotion_count = 0

    for row in prepared_rows:
        comment_id = row["source"]["record_id"]
        if comment_id not in raw_by_id:
            raise KeyError(f"Comment ID {comment_id} not found in raw splits")

        label_indices = raw_by_id[comment_id]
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
            "verified": True,
            "labeler": {
                "kind": "human",
                "model": None,
                "reasoning": None,
            },
        }
        records.append(record)

    output.parent.mkdir(parents=True, exist_ok=True)
    content = "".join(
        json.dumps(record, ensure_ascii=False, separators=(",", ":")) + "\n"
        for record in records
    )
    if not output.exists() or output.read_text(encoding="utf-8") != content:
        output.write_text(content, encoding="utf-8")

    print(f"Exported {len(records)} annotations to {output}")
    print(f"  Emotion-only: {emotion_count}")
    print(f"  Pure neutral: {pure_neutral_count}")
    print(f"  Neutral + emotion (neutral dropped): {neutral_resolved_count}")
    return records


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--prepared",
        type=Path,
        default=PREPARED_PATH,
        help="Path to prepared/short-text.jsonl",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=OUTPUT,
        help="Path to annotations/short-text.jsonl",
    )
    args = parser.parse_args()
    export_annotations(args.prepared, args.output)


if __name__ == "__main__":
    main()
