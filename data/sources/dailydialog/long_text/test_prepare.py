"""Check lossless preparation and rejection without overwriting prior output."""

from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest

from .prepare import prepare


class PrepareTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.candidates = Path(directory.name) / "candidates.jsonl"
        self.output = Path(directory.name) / "prepared.jsonl"
        self.rows = [
            {
                "source": {"dataset": "dailydialog", "record_id": record_id},
                "kind": "dialogue",
                "source_split": split,
                "units": [
                    {"text": text, "speaker_id": None, "emotion": "happiness", "act": "inform"}
                    for text in texts
                ],
            }
            for record_id, split, texts in (
                ("test-000002", "test", ["Hello ,  world !", "Hello ,  world !"]),
                ("validation-000012", "dev", ["Hello ,  world !", "I ’ m fine ."]),
                ("train-000022", "train", ["Fine ."]),
            )
        ]

    def write(self, rows):
        self.candidates.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")

    def test_preserves_context_text_split_and_ids_with_gaps(self):
        self.write(self.rows)
        before = self.candidates.read_bytes()
        report = prepare(self.candidates, self.output)
        rows = [json.loads(line) for line in self.output.read_text().splitlines()]
        expected = deepcopy(self.rows)
        for row in expected:
            for unit in row["units"]:
                del unit["emotion"], unit["act"]
        self.assertEqual(rows, expected)
        self.assertEqual(report, {"records": 3, "units": 5, "splits": {"train": 1, "dev": 1, "test": 1}})
        self.assertEqual(self.candidates.read_bytes(), before)
        saved = (self.output.read_bytes(), self.output.stat().st_mtime_ns)
        self.assertEqual(prepare(self.candidates, self.output), report)
        self.assertEqual((self.output.read_bytes(), self.output.stat().st_mtime_ns), saved)

    def test_rejects_bad_candidates_without_overwriting(self):
        self.write(self.rows)
        prepare(self.candidates, self.output)
        saved = self.output.read_bytes()
        cases = [([], "empty candidates")]
        for field, value in (("text", "  "), ("text", " Fine ."), ("speaker_id", "A"), ("emotion", "joy"), ("act", "invalid")):
            rows = deepcopy(self.rows)
            rows[-1]["units"][0][field] = value
            cases.append((rows, "invalid candidate unit"))
        rows = deepcopy(self.rows)
        rows[-1]["source_split"] = "test"
        cases.append((rows, "invalid record ID or source_split"))
        rows = deepcopy(self.rows)
        rows[-1]["source"]["record_id"] = "train-000000"
        cases.append((rows, "invalid record ID or source_split"))
        rows = deepcopy(self.rows)
        rows[-1]["units"] = []
        cases.append((rows, "invalid candidate fields"))
        rows = deepcopy(self.rows)
        rows[-1]["units"] = deepcopy(rows[0]["units"])
        cases.append((rows, "duplicate record ID or complete dialogue"))
        rows = deepcopy(self.rows)
        rows.append({**deepcopy(rows[-1]), "units": deepcopy(rows[1]["units"][:1])})
        cases.append((rows, "duplicate record ID or complete dialogue"))
        for rows, error in cases:
            with self.subTest(error=error, rows=rows):
                self.write(rows)
                with self.assertRaisesRegex(ValueError, error):
                    prepare(self.candidates, self.output)
                self.assertEqual(self.output.read_bytes(), saved)
        self.candidates.unlink()
        with self.assertRaisesRegex(FileNotFoundError, "Extract candidates first"):
            prepare(self.candidates, self.output)
        self.assertEqual(self.output.read_bytes(), saved)


if __name__ == "__main__":
    unittest.main()
