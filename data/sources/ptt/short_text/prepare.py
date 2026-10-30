"""Prepare PTT push candidates as short texts.

Run from the project root: uv run python -m data.sources.ptt.short_text.prepare
"""

from __future__ import annotations

import argparse
from collections import Counter
import json
import os
from pathlib import Path
import re


TASK_DIR = Path(__file__).resolve().parent
INPUT = TASK_DIR / "candidates.jsonl"
OUTPUT = TASK_DIR / "prepared.jsonl"
MAX_SHORT_TEXT_CHARS = 100
RECORD_ID = re.compile(
    r"[^/]+/M\.[^/]+/push-(?P<first>\d{5,})(?:-(?P<last>\d{5,}))?"
    r"/u-[^/]+/t-(?:\d{8}|unknown)(?:-(?P<last_time>\d{8}|unknown))?"
)


def read_candidates(path: Path) -> list[dict]:
    rows = []
    seen_ids = set()
    with path.open(encoding="utf-8") as stream:
        for number, line in enumerate(stream, 1):
            row = json.loads(line)
            location = f"{path}:{number}"
            if not isinstance(row, dict) or set(row) != {"text", "source"}:
                raise ValueError(f"{location}: expected text and source")
            source = row["source"]
            text = row["text"]
            if (
                not isinstance(text, str)
                or not text.strip()
                or not isinstance(source, dict)
                or set(source) != {"dataset", "record_id"}
                or source["dataset"] != "ptt"
                or not isinstance(source["record_id"], str)
            ):
                raise ValueError(f"{location}: invalid PTT candidate")
            record_id = source["record_id"]
            match = RECORD_ID.fullmatch(record_id)
            if match is None:
                raise ValueError(f"{location}: invalid PTT record_id")
            last = match.group("last")
            if (last is None) != (match.group("last_time") is None) or (
                last is not None and int(last) <= int(match.group("first"))
            ):
                raise ValueError(f"{location}: invalid push index range")
            if record_id in seen_ids:
                raise ValueError(f"{location}: duplicate record_id {record_id}")
            seen_ids.add(record_id)
            rows.append(row)
    if not rows:
        raise ValueError(f"{path}: no candidates")
    return rows


def short_text_length(text: str) -> int:
    return len(text.replace("\n", ""))


def prepare(input_path: Path, output_path: Path) -> Counter:
    candidates = read_candidates(input_path)
    counts = Counter(candidates=len(candidates))
    seen_text = set()
    prepared = []
    for row in candidates:
        text = row["text"]
        if short_text_length(text) > MAX_SHORT_TEXT_CHARS:
            counts["overlong"] += 1
        elif "\ufffd" in text:
            counts["invalid"] += 1
        elif text in seen_text:
            counts["duplicate"] += 1
        else:
            seen_text.add(text)
            prepared.append({"text": text, "source": row["source"]})
    if not prepared:
        raise ValueError("No eligible short-text candidates to prepare")

    content = "".join(
        json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n"
        for row in prepared
    )
    output_path.parent.mkdir(parents=True, exist_ok=True)
    if not output_path.exists() or output_path.read_text(encoding="utf-8") != content:
        temporary = output_path.with_suffix(output_path.suffix + ".part")
        try:
            temporary.write_text(content, encoding="utf-8")
            os.replace(temporary, output_path)
        finally:
            temporary.unlink(missing_ok=True)
    counts["prepared"] = len(prepared)
    return counts


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=INPUT)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args(argv)
    try:
        counts = prepare(args.input, args.output)
    except (OSError, ValueError) as error:
        parser.exit(1, f"Error: {error}\n")
    print(
        f"Prepared {counts['prepared']} unique short texts from {counts['candidates']} candidates; "
        f"excluded {counts['overlong']} over {MAX_SHORT_TEXT_CHARS} chars, "
        f"{counts['invalid']} invalid, and {counts['duplicate']} duplicate texts -> {args.output}"
    )


if __name__ == "__main__":
    main()
