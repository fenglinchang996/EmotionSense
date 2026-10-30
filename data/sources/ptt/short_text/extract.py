"""Extract adjacent PTT pushes as short-text candidates.

Run from the project root: uv run python -m data.sources.ptt.short_text.extract
"""

from __future__ import annotations

import argparse
import json
import os
import re
import unicodedata
from pathlib import Path
from urllib.parse import quote

TASK_DIR = Path(__file__).resolve().parent
SOURCE = TASK_DIR.parent
STRUCTURED = SOURCE / "structured"
OUTPUT = TASK_DIR / "candidates.jsonl"
URL_ONLY = re.compile(r"(?:https?://|www\.)\S+", re.IGNORECASE)
PUSH_TIME = re.compile(r"(\d{2})/(\d{2}) (\d{2}):(\d{2})")


def id_time(value: object) -> str:
    match = PUSH_TIME.fullmatch(value) if isinstance(value, str) else None
    return "".join(match.groups()) if match else "unknown"


def only_punctuation_or_numbers(text: str) -> bool:
    return all(
        char.isspace() or unicodedata.category(char)[0] in {"P", "N"}
        for char in text
    )


def candidate(
    board: str, article_id: str, user: object, parts: list[tuple[int, str, object]]
) -> dict:
    first, last = parts[0][0], parts[-1][0]
    suffix = f"push-{first:05d}"
    time = f"t-{id_time(parts[0][2])}"
    if last != first:
        suffix += f"-{last:05d}"
        time += f"-{id_time(parts[-1][2])}"
    account = quote(user, safe="") if isinstance(user, str) and user else "unknown"
    return {
        "text": "\n".join(text for _, text, _ in parts),
        "source": {
            "dataset": "ptt",
            "record_id": f"{board}/{article_id}/{suffix}/u-{account}/{time}",
        },
    }


def collect(input_dir: Path, output: Path) -> tuple[int, int, int, int, int, int]:
    paths = sorted(input_dir.glob("*/*.json"))
    if not paths:
        raise ValueError(f"No structured PTT articles found in {input_dir}")

    output.parent.mkdir(parents=True, exist_ok=True)
    temporary = output.with_suffix(output.suffix + ".part")
    articles = pushes = empty = url_only = non_textual = candidates = 0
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
                parts: list[tuple[int, str, object]] = []
                previous_user = None

                def flush() -> None:
                    nonlocal candidates, non_textual, parts
                    if parts:
                        row = candidate(
                            record["board"], record["article_id"], previous_user, parts
                        )
                        if only_punctuation_or_numbers(row["text"]):
                            non_textual += len(parts)
                        else:
                            destination.write(
                                json.dumps(row, ensure_ascii=False, separators=(",", ":"))
                                + "\n"
                            )
                            candidates += 1
                        parts = []

                for index, push in enumerate(record["pushes"]):
                    if not isinstance(push, dict) or not isinstance(
                        push.get("content"), str
                    ):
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
                    ):
                        flush()
                    parts.append((index, text, push.get("time")))
                    previous_user = user
                flush()
        os.replace(temporary, output)
    finally:
        temporary.unlink(missing_ok=True)
    return articles, pushes, empty, url_only, non_textual, candidates


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=STRUCTURED)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()
    try:
        articles, pushes, empty, url_only, non_textual, candidates = collect(args.input, args.output)
    except (OSError, ValueError) as error:
        parser.exit(1, f"Error: {error}\n")
    print(
        f"Extracted {candidates} candidates from {pushes} pushes in {articles} articles; "
        f"joined {pushes - empty - url_only - non_textual - candidates} pushes; "
        f"skipped {empty} empty, {url_only} URL-only, and {non_textual} "
        f"punctuation/number-only pushes -> {args.output}"
    )


if __name__ == "__main__":
    main()
