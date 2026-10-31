"""Check whole-dialogue deduplication and preservation of the first labels."""

import json
from pathlib import Path
import tempfile
import unittest

from .extract import extract


class ExtractTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.structured = Path(directory.name) / "structured"
        self.structured.mkdir()
        self.output = Path(directory.name) / "long_text" / "candidates.jsonl"

    def write_split(self, split, conversations):
        rows = [
            {"record_id": f"{split}-{i:06d}", "units": [
                {"text": text, "emotion": emotion, "act": act} for text in texts
            ]}
            for i, (texts, emotion, act) in enumerate(conversations, 1)
        ]
        (self.structured / f"{split}.jsonl").write_text(
            "".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8"
        )

    def fixture(self):
        self.write_split("test", [
            (["A", "B"], "no emotion", "question"),
            (["A", "B"], "happiness", "inform"),
            (["A", "B"], "sadness", "directive"),
        ])
        self.write_split("validation", [
            (["A", "B"], "anger", "directive"),
            (["C", "D"], "happiness", "inform"),
        ])
        self.write_split("train", [
            (["A", "B"], "no emotion", "question"),
            (["C", "D"], "happiness", "inform"),
            (["A", "E"], "sadness", "commissive"),
            (["AB"], "no emotion", "inform"),
            (["B", "A"], "no emotion", "inform"),
            (["A", "A"], "no emotion", "inform"),
            (["A", "A"], "no emotion", "inform"),
        ])

    def test_priority_context_boundaries_labels_and_group_counts(self):
        self.fixture()
        report = extract(self.structured, self.output)
        rows = [json.loads(line) for line in self.output.read_text().splitlines()]
        self.assertEqual([row["source"]["record_id"] for row in rows], [
            "test-000001", "validation-000002", "train-000003",
            "train-000004", "train-000005", "train-000006",
        ])
        self.assertEqual(rows[0]["units"], [
            {"text": text, "emotion": "no emotion", "act": "question", "speaker_id": None}
            for text in ("A", "B")
        ])
        self.assertEqual(rows[1]["source_split"], "dev")
        self.assertEqual(report["splits"], {
            "test": {"input": 3, "kept": 1, "duplicates": 2},
            "validation": {"input": 2, "kept": 1, "duplicates": 1},
            "train": {"input": 7, "kept": 4, "duplicates": 3},
        })
        self.assertEqual(report["records"], 6)
        self.assertEqual(report["units"], 11)
        self.assertEqual(report["duplicate_groups"], 3)
        self.assertEqual(report["emotion_conflict_groups"], 1)
        self.assertEqual(report["act_conflict_groups"], 1)
        before = (self.output.read_bytes(), self.output.stat().st_mtime_ns)
        self.assertEqual(extract(self.structured, self.output), report)
        self.assertEqual((self.output.read_bytes(), self.output.stat().st_mtime_ns), before)

    def test_invalid_late_input_keeps_existing_candidates(self):
        self.fixture()
        extract(self.structured, self.output)
        before = self.output.read_bytes()
        self.write_split("test", [(["Changed"], "no emotion", "inform")])
        self.write_split("train", [(["   "], "no emotion", "inform")])
        with self.assertRaisesRegex(ValueError, "invalid structured unit"):
            extract(self.structured, self.output)
        self.assertEqual(self.output.read_bytes(), before)


if __name__ == "__main__":
    unittest.main()
