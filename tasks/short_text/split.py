import hashlib

from .common import FULL_PATH, SPLIT_NAMES, SPLITS_DIR, read_jsonl, write_jsonl


def assign_split(source: dict) -> str:
    key = f"{source['dataset']}:{source['record_id']}".encode()
    bucket = int.from_bytes(hashlib.sha256(key).digest(), "big") % 10
    if bucket < 8:
        return "train"
    if bucket == 8:
        return "dev"
    return "test"


def make_split(rows: list[dict]) -> dict[str, list[dict]]:
    splits = {name: [] for name in SPLIT_NAMES}

    for row in rows:
        split_name = row.get("source_split") or assign_split(row["source"])
        splits[split_name].append(row)

    return splits


def write_splits(splits: dict[str, list[dict]]) -> None:
    for name in SPLIT_NAMES:
        path = SPLITS_DIR / f"short-text.{name}.jsonl"
        rows = splits[name]
        write_jsonl(path, rows)
        print(f"{name}: {len(rows)} records -> {path}")


def main():
    rows = read_jsonl(FULL_PATH)
    splits = make_split(rows)
    write_splits(splits)


if __name__ == "__main__":
    main()
