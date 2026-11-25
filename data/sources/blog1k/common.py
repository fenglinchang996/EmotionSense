from pathlib import Path

SOURCE_DIR = Path(__file__).resolve().parent
RAW = SOURCE_DIR / "raw" / "blog1000.csv.gz"
STRUCTURED = SOURCE_DIR / "structured"
EXTRACTED = SOURCE_DIR / "extracted.jsonl"
PREPARED = SOURCE_DIR / "prepared.jsonl"
SPLITS = ("test", "dev", "train")
