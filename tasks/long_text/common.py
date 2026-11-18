import tomllib
from pathlib import Path

from taxonomy.encoding import load_mapping
from utils.jsonl import read_jsonl, write_jsonl

TASK_DIR = Path(__file__).resolve().parent
CONFIG_PATH = TASK_DIR / "config.toml"
ROOT = TASK_DIR.parent.parent
ARTIFACTS_DIR = ROOT / "artifacts"

SOURCE_PATH = ROOT / "data" / "sources" / "dailydialog" / "annotations.jsonl"
ANNOTATIONS_DIR = TASK_DIR / "annotations"
FULL_PATH = ANNOTATIONS_DIR / "long-text.full.jsonl"

SPLITS_DIR = ANNOTATIONS_DIR / "splits"
SPLIT_NAMES = ("train", "dev", "test")


def load_config(path: Path = CONFIG_PATH) -> dict:
    content = path.read_text(encoding="utf-8")
    return tomllib.loads(content)


def get_checkpoint_path(config: dict) -> Path:
    mapping_name = config["taxonomy"]["mapping"].replace("-", "_")
    suffix = "_weighted" if config["train"]["use_pos_weight"] else ""
    return ARTIFACTS_DIR / f"long_text_{mapping_name}{suffix}.pt"
