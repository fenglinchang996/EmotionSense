from tasks.processing import make_splits
from tasks.processing import write_splits as write_task_splits

from .common import FULL_PATH, SPLITS_DIR, read_jsonl


def write_splits(splits: dict[str, list[dict]]) -> None:
    write_task_splits(splits, SPLITS_DIR, "short-text")


def main():
    rows = read_jsonl(FULL_PATH)
    splits = make_splits(rows)
    write_splits(splits)


if __name__ == "__main__":
    main()
