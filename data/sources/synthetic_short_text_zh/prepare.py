"""Dispatch data preparation to the selected task.

Task options: uv run python -m data.sources.synthetic_short_text_zh.short_text.prepare --help
"""

import argparse

from .short_text.prepare import main as prepare_short_text

PREPARERS = {"short_text": prepare_short_text}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--task", required=True, choices=PREPARERS)
    args, task_args = parser.parse_known_args()
    PREPARERS[args.task](task_args)


if __name__ == "__main__":
    main()
