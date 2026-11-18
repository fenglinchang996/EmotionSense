from pathlib import Path

SOURCE_DIR = Path(__file__).resolve().parent
STRUCTURED = SOURCE_DIR / "structured"
EXTRACTED = SOURCE_DIR / "extracted.jsonl"
PREPARED = SOURCE_DIR / "prepared.jsonl"
SPLITS = ("test", "validation", "train")
