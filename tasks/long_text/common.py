import tomllib
from datetime import datetime
from pathlib import Path

from taxonomy.encoding import load_mapping
from utils.jsonl import read_jsonl, write_jsonl

TASK_DIR = Path(__file__).resolve().parent
CONFIG_PATH = TASK_DIR / "config.toml"
ROOT = TASK_DIR.parent.parent
ARTIFACTS_DIR = ROOT / "artifacts"

SOURCES_DIR = ROOT / "data" / "sources"
ANNOTATIONS_DIR = TASK_DIR / "annotations"


def create_model_dir(models_dir: Path) -> Path:
    model_id = datetime.now().strftime("%Y-%m-%d_%H%M%S_%f")
    model_dir = models_dir / model_id
    model_dir.mkdir(parents=True, exist_ok=False)
    return model_dir


def load_config(mode: str, path: Path = CONFIG_PATH) -> dict:
    content = path.read_text(encoding="utf-8")
    return tomllib.loads(content)[mode]


def get_annotations_dir(mode: str) -> Path:
    return ANNOTATIONS_DIR / mode


def get_artifacts_dir(mode: str) -> Path:
    return ARTIFACTS_DIR / "long_text" / mode
