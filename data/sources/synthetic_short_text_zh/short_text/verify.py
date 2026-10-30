"""Verify synthetic_short_text_zh raw batches against blind re-annotations.

Checks:
1. Annotation schema and taxonomy label validity (including exclusive rules).
2. Exact 1-to-1 alignment of record_id and text between raw/prepared and annotations.
3. Blind re-annotation hit rate (whether seed_label is present in annotated labels).
4. Character length and label distributions.

Run from the project root:
    uv run python -m data.sources.synthetic_short_text_zh.short_text.verify
"""

import argparse
import json
from collections import Counter
from pathlib import Path

from data.common.annotation_inspect import (
    TAXONOMY_PATH as TAXONOMY,
)
from data.common.annotation_inspect import (
    check_labels,
    decision_path,
    read_decisions,
    read_jsonl,
    validate,
)

TASK_DIR = Path(__file__).resolve().parent
SOURCE_DIR = TASK_DIR.parent
BATCHES_DIR = SOURCE_DIR / "raw" / "batches"
BLIND_PARTS_DIR = SOURCE_DIR / "raw" / "blind_annotations"
PREPARED_PATH = TASK_DIR / "prepared.jsonl"
DATASET_NAME = "synthetic_short_text_zh"
DEFAULT_ANNOTATION_PATH = decision_path(DATASET_NAME)


def update_parts_labeler(model: str, reasoning: str) -> None:
    if not BLIND_PARTS_DIR.exists():
        return
    labeler = {"kind": "llm", "model": model, "reasoning": reasoning}
    for p in sorted(BLIND_PARTS_DIR.glob("part_*.jsonl")):
        updated_lines = []
        for line in p.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            item = json.loads(line)
            rid = (
                item["record_id"]
                if "record_id" in item
                else item["source"]["record_id"]
            )
            compact = {
                "record_id": rid,
                "labels": item["labels"],
                "evidence": item["evidence"],
                "labeler": labeler,
            }
            updated_lines.append(
                json.dumps(compact, ensure_ascii=False, separators=(",", ":")) + "\n"
            )
        p.write_text("".join(updated_lines), encoding="utf-8")


def assemble_from_parts(output_path: Path) -> int:
    if not BLIND_PARTS_DIR.exists():
        return 0
    part_files = sorted(BLIND_PARTS_DIR.glob("part_*.jsonl"))
    if not part_files:
        return 0
    prepared_rows = read_jsonl(PREPARED_PATH)
    prepared_by_id = {r["source"]["record_id"]: r for r in prepared_rows}

    part_by_id = {}
    for p in part_files:
        for line_no, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
            if not line.strip():
                continue
            item = json.loads(line)
            rid = (
                item["record_id"]
                if "record_id" in item
                else item["source"]["record_id"]
            )
            if rid not in prepared_by_id:
                raise ValueError(f"{p}:{line_no}: unknown record_id {rid}")
            if rid in part_by_id:
                raise ValueError(f"{p}:{line_no}: duplicate record_id {rid}")
            if "labeler" not in item:
                raise ValueError(
                    f"{p}:{line_no}: missing labeler in blind annotation part"
                )
            prep = prepared_by_id[rid]
            part_by_id[rid] = {
                "text": prep["text"],
                "source": prep["source"],
                "labels": item["labels"],
                "taxonomy_version": item.get("taxonomy_version", "fine"),
                "verified": item.get("verified", False),
                "evidence": item["evidence"],
                "labeler": item["labeler"],
            }

    if len(part_by_id) != len(prepared_rows):
        missing = sorted(set(prepared_by_id) - set(part_by_id))
        raise ValueError(
            f"Blind annotation parts incomplete: have {len(part_by_id)}/{len(prepared_rows)} (missing e.g. {missing[:5]})"
        )

    ordered = [part_by_id[r["source"]["record_id"]] for r in prepared_rows]
    existing = read_decisions(output_path, DATASET_NAME) if output_path.exists() else {}
    additions = []
    for row in ordered:
        rid = row["source"]["record_id"]
        revisions = existing.get((rid, row["taxonomy_version"]))
        if not revisions:
            additions.append(row)
        elif revisions[-1]["text"] != row["text"]:
            raise ValueError(
                f"Changed text needs an explicit annotation decision for {rid}"
            )
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("a", encoding="utf-8") as stream:
        for row in additions:
            stream.write(
                json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n"
            )
    return len(additions)


def load_raw_map() -> dict[str, dict]:
    raw_map = {}
    for path in sorted(BATCHES_DIR.glob("batch_*.jsonl")):
        for line_no, line in enumerate(
            path.read_text(encoding="utf-8").splitlines(), 1
        ):
            if not line.strip():
                continue
            entry = json.loads(line)
            rid = entry["record_id"]
            if rid in raw_map:
                raise ValueError(f"{path}:{line_no}: duplicate record_id {rid}")
            raw_map[rid] = entry
    return raw_map


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--annotations",
        type=Path,
        default=DEFAULT_ANNOTATION_PATH,
        help="Path to annotations JSONL file",
    )
    parser.add_argument(
        "--set-labeler-model",
        type=str,
        default=None,
        help="Explicitly set user-confirmed labeler.model in blind annotation part files",
    )
    parser.add_argument(
        "--set-labeler-reasoning",
        type=str,
        default=None,
        help="Explicitly set user-confirmed labeler.reasoning in blind annotation part files",
    )
    args = parser.parse_args()

    if bool(args.set_labeler_model) != bool(args.set_labeler_reasoning):
        raise ValueError(
            "Provide both --set-labeler-model and --set-labeler-reasoning together"
        )
    if args.set_labeler_model and args.set_labeler_reasoning:
        update_parts_labeler(args.set_labeler_model, args.set_labeler_reasoning)

    raw_map = load_raw_map()
    if not raw_map:
        raise FileNotFoundError(f"No raw batch records found under {BATCHES_DIR}")
    assembled = assemble_from_parts(args.annotations)
    if assembled:
        print(
            f"Saved {assembled} new blind annotation decisions into {args.annotations}"
        )
    if not args.annotations.exists():
        raise FileNotFoundError(f"Missing annotation file: {args.annotations}")

    prepared_rows = read_jsonl(PREPARED_PATH)
    decisions = read_decisions(args.annotations, DATASET_NAME)
    ann_rows = []
    for prepared in prepared_rows:
        rid = prepared["source"]["record_id"]
        revisions = decisions.get((rid, "fine"))
        if not revisions:
            raise ValueError(f"Missing annotation decision for {rid}")
        if revisions[-1]["text"] != prepared["text"]:
            raise ValueError(f"Changed text needs a decision for {rid}")
        ann_rows.append(revisions[-1])
    taxonomy = read_jsonl(TAXONOMY)

    # Validate format and taxonomy constraints
    seen_ids = set()
    seen_texts = set()
    for idx, row in enumerate(ann_rows, 1):
        loc = f"{args.annotations}:{idx}"
        text, rid = validate(row, DATASET_NAME, loc)
        if rid in seen_ids:
            raise ValueError(f"{loc}: duplicate record_id {rid}")
        if text in seen_texts:
            raise ValueError(f"{loc}: duplicate text {text[:40]}")
        seen_ids.add(rid)
        seen_texts.add(text)
        if rid not in raw_map:
            raise ValueError(f"{loc}: record_id {rid} not found in raw batches")
        raw_entry = raw_map[rid]
        if text != raw_entry["text"].strip():
            raise ValueError(f"{loc}: text mismatch with raw batch for {rid}")

    check_labels(ann_rows, taxonomy, args.annotations)

    # Compare blind annotations with seed_label
    hits = 0
    misses = []
    label_counter = Counter()
    seed_counter = Counter()
    lengths = []

    for row in ann_rows:
        rid = row["source"]["record_id"]
        raw_entry = raw_map[rid]
        seed = raw_entry["seed_label"]
        seed_counter[seed] += 1
        labels = row["labels"]
        for lb in labels:
            label_counter[lb] += 1
        lengths.append(len(row["text"]))

        if seed in labels:
            hits += 1
        else:
            misses.append((rid, seed, labels, row["text"]))

    total = len(ann_rows)
    print(f"Verified {total} annotated records against {len(raw_map)} raw records.")
    print(f"Seed label hit rate: {hits}/{total} ({hits / total:.1%})")
    print(
        f"Text length (chars): min={min(lengths)}, median={sorted(lengths)[total // 2]}, max={max(lengths)}"
    )
    print(f"Distinct fine labels present: {len(label_counter)} / {len(taxonomy)}")
    fine_counts = [label_counter[item["id"]] for item in taxonomy]
    print(
        f"Fine label frequency (across 58 classes): min={min(fine_counts)}, median={sorted(fine_counts)[len(fine_counts) // 2]}, max={max(fine_counts)}"
    )
    print("Top 10 fine labels:", dict(label_counter.most_common(10)))
    print("Bottom 10 fine labels:", dict(label_counter.most_common()[-10:]))

    if misses:
        print(f"\nRecords where seed_label was not in blind labels ({len(misses)}):")
        for rid, seed, labels, text in misses[:20]:
            print(f"  - {rid}: seed={seed} | blind={labels} | text={text}")


if __name__ == "__main__":
    main()
