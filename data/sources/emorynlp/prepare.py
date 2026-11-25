from pathlib import Path

from data.common.processing import run_prepare

from .common import EXTRACTED, PREPARED


def prepare(input_path: Path = EXTRACTED, output: Path = PREPARED):
    return run_prepare(input_path, output)


if __name__ == "__main__":
    prepare()
