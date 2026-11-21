import argparse
from pathlib import Path

from tasks.processing import make_splits
from tasks.processing import write_splits as write_task_splits

from .common import get_annotations_dir, read_jsonl


def write_splits(splits: dict[str, list[dict]], output_dir: Path) -> None:
    write_task_splits(splits, output_dir, "long-text")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("article", "dialogue"))
    args = parser.parse_args()

    annotations_dir = get_annotations_dir(args.mode)
    rows = read_jsonl(annotations_dir / "long-text.full.jsonl")
    splits = make_splits(rows)
    write_splits(splits, annotations_dir / "splits")


if __name__ == "__main__":
    main()
