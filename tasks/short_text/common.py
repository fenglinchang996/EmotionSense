import tomllib
from pathlib import Path

from taxonomy.encoding import load_mapping
from utils.jsonl import read_jsonl, write_jsonl

TASK_DIR = Path(__file__).resolve().parent
CONFIG_PATH = TASK_DIR / "config.toml"
ROOT = TASK_DIR.parent.parent
ARTIFACTS_DIR = ROOT / "artifacts"
SOURCES_DIR = ROOT / "data" / "sources"

ANNOTATIONS_DIR = TASK_DIR / "annotations"
FULL_PATH = ANNOTATIONS_DIR / "short-text.full.jsonl"

SPLITS_DIR = ANNOTATIONS_DIR / "splits"


def load_config(path: Path = CONFIG_PATH) -> dict:
    with path.open("rb") as file:
        return tomllib.load(file)


def get_checkpoint_path(config: dict) -> Path:
    mapping_name = config["taxonomy"]["mapping"].replace("-", "_")
    mapping_version = config["taxonomy"]["mapping_version"]
    version_suffix = "" if mapping_version == "v1" else f"_{mapping_version}"
    use_pos_weight = config["train"]["use_pos_weight"]
    return (
        ARTIFACTS_DIR
        / f"short_text_{mapping_name}{version_suffix}{'_weighted' if use_pos_weight else ''}.pt"
    )
