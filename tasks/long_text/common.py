import tomllib
from datetime import datetime
from pathlib import Path

from taxonomy.encoding import load_mapping
from utils.jsonl import read_jsonl, write_jsonl

TASK_DIR = Path(__file__).resolve().parent
CONFIG_PATH = TASK_DIR / "config.toml"
ROOT = TASK_DIR.parent.parent
ARTIFACTS_DIR = ROOT / "artifacts"
MODELS_DIR = ARTIFACTS_DIR / "long_text" / "models"

SOURCES_DIR = ROOT / "data" / "sources"
ANNOTATIONS_DIR = TASK_DIR / "annotations"
FULL_PATH = ANNOTATIONS_DIR / "long-text.full.jsonl"

SPLITS_DIR = ANNOTATIONS_DIR / "splits"


def create_model_dir() -> Path:
    model_id = datetime.now().strftime("%Y-%m-%d_%H%M%S_%f")
    model_dir = MODELS_DIR / model_id
    model_dir.mkdir(parents=True, exist_ok=False)
    return model_dir


def load_config(path: Path = CONFIG_PATH) -> dict:
    content = path.read_text(encoding="utf-8")
    return tomllib.loads(content)
