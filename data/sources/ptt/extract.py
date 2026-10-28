"""Extract adjacent PTT pushes for later short-text screening.

Run from the project root: uv run python -m data.sources.ptt.extract
"""

from __future__ import annotations

import argparse
from datetime import datetime
import json
import os
import re
from pathlib import Path


SOURCE = Path(__file__).resolve().parent
STRUCTURED = SOURCE / "structured"
OUTPUT = SOURCE / "candidates" / "short-text.jsonl"
URL_ONLY = re.compile(r"(?:https?://|www\.)\S+", re.IGNORECASE)
PUSH_TIME = re.compile(r"(\d{2})/(\d{2}) (\d{2}):(\d{2})")


def parsed_time(value: object) -> datetime | None:
    if not isinstance(value, str) or not (match := PUSH_TIME.fullmatch(value)):
        return None
    try:
        return datetime(2000, *map(int, match.groups()))
    except ValueError:
        return None


def adjacent_minute(previous: object, current: object) -> bool:
    first, second = parsed_time(previous), parsed_time(current)
    if first is None or second is None:
        return False
    minutes = int((second - first).total_seconds() // 60)
    if first.month == 12 and first.day == 31 and second.month == 1 and second.day == 1:
        minutes += 366 * 24 * 60
    return minutes in (0, 1)


def candidate(board: str, article_id: str, parts: list[tuple[int, str]]) -> dict:
    first, last = parts[0][0], parts[-1][0]
    suffix = f"push-{first:05d}"
    if last != first:
        suffix += f"-{last:05d}"
    return {
        "text": "\n".join(text for _, text in parts),
        "source": {"dataset": "ptt", "record_id": f"{board}:{article_id}:{suffix}"},
    }


def collect(input_dir: Path, output: Path) -> tuple[int, int, int, int, int]:
    paths = sorted(input_dir.glob("*/*.json"))
    if not paths:
        raise ValueError(f"No structured PTT articles found in {input_dir}")

    output.parent.mkdir(parents=True, exist_ok=True)
    temporary = output.with_suffix(output.suffix + ".part")
    articles = pushes = empty = url_only = candidates = 0
    try:
        with temporary.open("w", encoding="utf-8") as destination:
            for path in paths:
                record = json.loads(path.read_text(encoding="utf-8"))
                if (
                    not isinstance(record, dict)
                    or record.get("board") != path.parent.name
                    or record.get("article_id") != path.stem
                    or not isinstance(record.get("pushes"), list)
                ):
                    raise ValueError(f"Invalid structured article: {path}")
                articles += 1
                parts: list[tuple[int, str]] = []
                previous_user = previous_time = None

                def flush() -> None:
                    nonlocal candidates, parts
                    if parts:
                        row = candidate(record["board"], record["article_id"], parts)
                        destination.write(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n")
                        candidates += 1
                        parts = []

                for index, push in enumerate(record["pushes"]):
                    if not isinstance(push, dict) or not isinstance(push.get("content"), str):
                        raise ValueError(f"Invalid push at {path}:pushes[{index}]")
                    pushes += 1
                    text = push["content"].strip()
                    if not text:
                        flush()
                        empty += 1
                        continue
                    if URL_ONLY.fullmatch(text):
                        flush()
                        url_only += 1
                        continue
                    user = push.get("user_id")
                    if not (
                        parts
                        and isinstance(user, str)
                        and user
                        and user == previous_user
                        and adjacent_minute(previous_time, push.get("time"))
                    ):
                        flush()
                    parts.append((index, text))
                    previous_user, previous_time = user, push.get("time")
                flush()
        os.replace(temporary, output)
    finally:
        temporary.unlink(missing_ok=True)
    return articles, pushes, empty, url_only, candidates


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=STRUCTURED)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()
    try:
        articles, pushes, empty, url_only, candidates = collect(args.input, args.output)
    except (OSError, ValueError) as error:
        parser.exit(1, f"Error: {error}\n")
    print(
        f"Extracted {candidates} candidates from {pushes} pushes in {articles} articles; "
        f"joined {pushes - empty - url_only - candidates} pushes; "
        f"skipped {empty} empty and {url_only} URL-only pushes -> {args.output}"
    )


if __name__ == "__main__":
    main()
