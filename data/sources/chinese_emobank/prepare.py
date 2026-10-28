"""Prepare extracted Chinese EmoBank short texts."""

import json

from .extract import SOURCE, load_candidates

OUTPUT = SOURCE / "prepared" / "short-text.jsonl"
def main() -> None:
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
