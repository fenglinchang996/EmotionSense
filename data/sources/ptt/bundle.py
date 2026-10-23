"""Export each PTT board's structured articles as JSONL under the PTT folder."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

DEFAULT_OUTPUT_DIR = Path(__file__).resolve().parent / "exports"


def reject_non_json_constant(value: str) -> None:
    raise ValueError(f"Invalid JSON constant: {value}")


def bundle_board(board_dir: Path, output_dir: Path = DEFAULT_OUTPUT_DIR) -> int:
    paths = sorted(board_dir.glob("*.json"))
    output_dir.mkdir(parents=True, exist_ok=True)
    output = output_dir / f"{board_dir.name}.jsonl"
    temporary = output.with_suffix(".jsonl.part")
    seen: set[str] = set()
    try:
        with temporary.open("w", encoding="utf-8") as destination:
            for path in paths:
                try:
                    record = json.loads(
                        path.read_text(encoding="utf-8"), parse_constant=reject_non_json_constant
                    )
                except (OSError, ValueError) as exc:
                    raise ValueError(f"Cannot read {path}: {exc}") from exc
                if not isinstance(record, dict) or record.get("board") != board_dir.name:
                    raise ValueError(f"Board mismatch in {path}")
                article_id = record.get("article_id")
                if article_id != path.stem or article_id in seen:
                    raise ValueError(f"Article ID mismatch or duplicate in {path}")
                seen.add(article_id)
                destination.write(
                    json.dumps(record, ensure_ascii=False, allow_nan=False, separators=(",", ":")) + "\n"
                )
        os.replace(temporary, output)
    finally:
        temporary.unlink(missing_ok=True)
    return len(paths)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--input", type=Path, default=Path(__file__).resolve().parent / "structured",
        help="Directory containing one JSON subdirectory per board",
    )
    parser.add_argument(
        "--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR,
        help="Directory for temporary JSONL exports (default: data/sources/ptt/exports)",
    )
    args = parser.parse_args()
    try:
        boards = sorted(
            path for path in args.input.iterdir() if path.is_dir() and any(path.glob("*.json"))
        )
        if not boards:
            parser.error(f"No board directories found in {args.input}")
        total = 0
        for board in boards:
            count = bundle_board(board, args.output_dir)
            print(f"{board.name}: {count} articles -> {args.output_dir / (board.name + '.jsonl')}")
            total += count
        print(f"Total: {total} articles across {len(boards)} boards")
    except (OSError, ValueError) as exc:
        parser.exit(1, f"Error: {exc}\n")


if __name__ == "__main__":
    main()
