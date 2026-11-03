"""Split complete records according to their original source_split."""

from .common import FULL_PATH, SPLIT_NAMES, SPLITS_DIR, read_jsonl, write_jsonl


def make_splits(rows: list[dict]) -> dict[str, list[dict]]:
    splits = {name: [] for name in SPLIT_NAMES}

    for row in rows:
        split_name = row["source_split"]
        splits[split_name].append(row)

    return splits


def write_splits(splits: dict[str, list[dict]]) -> None:
    for name in SPLIT_NAMES:
        path = SPLITS_DIR / f"long-text.{name}.jsonl"
        rows = splits[name]
        write_jsonl(path, rows)
        print(f"{name}: {len(rows)} records -> {path}")


def main():
    rows = read_jsonl(FULL_PATH)
    splits = make_splits(rows)
    write_splits(splits)


if __name__ == "__main__":
    main()
