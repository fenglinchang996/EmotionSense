from pathlib import Path

from data.common.processing import run_prepare

from .common import EXTRACTED, PREPARED

SHUFFLE_SEED = 42


def prepare(input_path: Path = EXTRACTED, output: Path = PREPARED):
    return run_prepare(input_path, output, shuffle_seed=SHUFFLE_SEED)


if __name__ == "__main__":
    prepare()
