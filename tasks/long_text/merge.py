"""Merge integrated source annotations into the long-text task dataset."""

from .common import FULL_PATH, SOURCE_PATH, read_jsonl, write_jsonl


def merge_annotations() -> int:
    records = read_jsonl(SOURCE_PATH)
    write_jsonl(FULL_PATH, records)
    return len(records)


def main() -> None:
    count = merge_annotations()
    print(f"Merged {count} records into {FULL_PATH}")


if __name__ == "__main__":
    main()
