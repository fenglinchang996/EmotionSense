"""Check boundary trimming, source alignment, and rejection of malformed inputs."""

import json
import tempfile
import unittest
from pathlib import Path

from .structure import SPLITS, structure


class StructureTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.raw = Path(self.directory.name) / "raw"
        self.output = Path(self.directory.name) / "structured"
        for split in SPLITS:
            directory = self.raw / split
            directory.mkdir(parents=True)
            # Duplicate text with different labels must survive independently.
            self.write(
                split, "", "\t Hello ,  world ! \t__eou__  I ’ m fine . __eou__ \n" * 2
            )
            self.write(split, "emotion_", "0 4\n6 0\n")
            self.write(split, "act_", "2 1\n1 4\n")

    def write(self, split, field, content):
        (self.raw / split / f"dialogues_{field}{split}.txt").write_text(
            content, encoding="utf-8"
        )

    def test_trims_edges_preserves_contents_duplicates_labels_and_ids(self):
        report = structure(self.raw, self.output)
        for split in SPLITS:
            rows = [
                json.loads(line)
                for line in (self.output / f"{split}.jsonl").read_text().splitlines()
            ]
            self.assertEqual(report[split], {"records": 2, "units": 4})
            self.assertEqual(
                [r["record_id"] for r in rows], [f"{split}-000001", f"{split}-000002"]
            )
            self.assertTrue(all(set(r) == {"record_id", "units"} for r in rows))
            self.assertEqual(
                rows[0]["units"],
                [
                    {
                        "text": "Hello ,  world !",
                        "emotion": "no emotion",
                        "act": "question",
                    },
                    {"text": "I ’ m fine .", "emotion": "happiness", "act": "inform"},
                ],
            )
            self.assertEqual(rows[1]["units"][0]["emotion"], "surprise")
            self.assertEqual(rows[1]["units"][1]["act"], "commissive")
        before = {
            p.name: (p.read_bytes(), p.stat().st_mtime_ns)
            for p in self.output.iterdir()
        }
        structure(self.raw, self.output)
        self.assertEqual(
            before,
            {
                p.name: (p.read_bytes(), p.stat().st_mtime_ns)
                for p in self.output.iterdir()
            },
        )

    def test_rejects_bad_inputs_before_replacing_any_split(self):
        structure(self.raw, self.output)
        before = {p.name: p.read_bytes() for p in self.output.iterdir()}
        # Earlier valid changes must not be saved when the last split is invalid.
        self.write("train", "emotion_", "1 2\n3 5\n")
        cases = [
            ("emotion_", "0 4\n", "line counts"),
            ("emotion_", "0\n6 0\n", "utterances=2"),
            ("emotion_", "7 4\n6 0\n", "unknown emotion IDs"),
            ("act_", "0 1\n1 4\n", "act IDs"),
            ("", "Hello __eou__ extra text\nHello __eou__\n", "final __eou__"),
            ("", "Hello __eou__   __eou__\nHello __eou__\n", "empty utterance"),
        ]
        for field, content, error in cases:
            with self.subTest(field=field, error=error):
                path = self.raw / "test" / f"dialogues_{field}test.txt"
                original = path.read_bytes()
                self.write("test", field, content)
                with self.assertRaisesRegex(ValueError, error):
                    structure(self.raw, self.output)
                self.assertEqual(
                    before, {p.name: p.read_bytes() for p in self.output.iterdir()}
                )
                path.write_bytes(original)


if __name__ == "__main__":
    unittest.main()
