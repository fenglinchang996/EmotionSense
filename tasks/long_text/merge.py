import argparse
from pathlib import Path

from tasks.processing import merge_annotations as merge_sources

from .common import SOURCES_DIR, get_annotations_dir, load_config


def merge_annotations(mode: str) -> tuple[int, Path]:
    config = load_config(mode)
    output_path = get_annotations_dir(mode) / "long-text.full.jsonl"
    count = merge_sources(SOURCES_DIR, config["data"]["datasets"], output_path)
    return count, output_path


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("article", "dialogue"))
    args = parser.parse_args()

    count, output_path = merge_annotations(args.mode)

    print(f"Merged {count} records into {output_path}")


if __name__ == "__main__":
    main()
