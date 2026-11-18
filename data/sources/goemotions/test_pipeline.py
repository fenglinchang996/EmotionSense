"""Exercise raw parsing, cleaning, split priority, and prepared ordering together."""

import tempfile
import unittest
from pathlib import Path

from utils.jsonl import read_jsonl

from .extract import extract
from .prepare import prepare
from .structure import structure


class PipelineTests(unittest.TestCase):
    def test_preserves_source_labels_and_train_priority_after_trimming(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            raw = root / "raw"
            raw.mkdir()
            (raw / "emotions.txt").write_text("joy\nneutral\n")
            for split, text in {
                "train": "  Hello!  \t0,1\tfirst\n   \t1\tempty\nOther\t0\tsecond\n",
                "dev": "Hello!\t1\tduplicate-dev\nDev\t1\tthird\n",
                "test": "Hello!\t0\tduplicate-test\nTest\t0\tfourth\n",
            }.items():
                (raw / f"{split}.tsv").write_text(text)
            structured = root / "structured"
            extracted = root / "extracted.jsonl"
            prepared = root / "prepared.jsonl"
            structure(raw, structured)
            rows = read_jsonl(structured / "train.jsonl")
            self.assertEqual(len(rows), 3)
            self.assertEqual(rows[0]["units"][0]["text"], "  Hello!  ")
            self.assertEqual(rows[1]["units"][0]["text"], "   ")
            counts = extract(structured, extracted)
            self.assertEqual(counts["skipped"], 1)
            self.assertEqual(counts["duplicate"], 2)
            prepare(extracted, prepared)
            self.assertEqual(
                read_jsonl(prepared),
                [
                    {
                        "source": {"dataset": "goemotions", "record_id": record_id},
                        "kind": "short_text",
                        "source_split": split,
                        "units": [
                            {"text": text, "speaker_id": None, "original_labels": labels}
                        ],
                    }
                    for record_id, split, text, labels in (
                        ("first", "train", "Hello!", ["joy", "neutral"]),
                        ("second", "train", "Other", ["joy"]),
                        ("third", "dev", "Dev", ["neutral"]),
                        ("fourth", "test", "Test", ["joy"]),
                    )
                ],
            )


if __name__ == "__main__":
    unittest.main()
