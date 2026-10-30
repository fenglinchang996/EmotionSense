"""Prepare extracted Chinese EmoBank short texts."""

import argparse
import json

from .extract import TASK_DIR, load_candidates

OUTPUT = TASK_DIR / "prepared.jsonl"


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args(argv)
    candidates = load_candidates()
    rows = [
        {
            "text": candidate["text"],
            "source": candidate["source"],
        }
        for candidate in candidates
    ]
    content = "".join(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n" for row in rows)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    if not OUTPUT.exists() or OUTPUT.read_text(encoding="utf-8") != content:
        OUTPUT.write_text(content, encoding="utf-8")
    print(f"Prepared {len(rows)} records in {OUTPUT}")


if __name__ == "__main__":
    main()
