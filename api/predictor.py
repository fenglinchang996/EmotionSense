import json
import random
from pathlib import Path

TAXONOMY_PATH = (
    Path(__file__).resolve().parent.parent / "taxonomy" / "taxonomy-go.jsonl"
)

with TAXONOMY_PATH.open(encoding="utf-8") as file:
    EMOTIONS_IDS = [json.loads(line)["id"] for line in file if line.strip()]


def predict(text: str) -> list[str]:
    return [random.choice(EMOTIONS_IDS)]
