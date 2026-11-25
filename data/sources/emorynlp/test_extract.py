"""Check whole-scene filtering and lossless conversion of retained utterances."""

import tempfile
import unittest
from copy import deepcopy
from pathlib import Path

from utils.jsonl import read_jsonl, write_jsonl

from .extract import clean_record, dialogue_key, extract


def scene(scene_id="s01_e01_c01", split="train"):
    return {
        "scene_id": scene_id,
        "source_split": split,
        "utterances": [
            {
                "utterance_id": f"{scene_id}_u{number:03d}",
                "speakers": [speaker],
                "transcript": text,
                "tokens": [],
                "emotion": emotion,
            }
            for number, speaker, text, emotion in (
                (2, "Rachel Green", "  Hello!  ", "Joyful"),
                (4, "Phoebe Buffay", "Hello!", "Neutral"),
            )
        ],
    }


class ExtractTests(unittest.TestCase):
    def test_filters_entire_scene_without_mutating_input(self):
        for speakers in (["Rachel Green", "Phoebe Buffay"], ["#ALL#"]):
            with self.subTest(speakers=speakers):
                record = scene()
                record["utterances"][1]["speakers"] = speakers
                before = deepcopy(record)
                self.assertIsNone(clean_record(record))
                self.assertEqual(record, before)

    def test_dedup_keeps_first_record_and_its_labels(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for split in ("train", "dev", "test"):
                rows = [scene(f"{split}-{i}", split) for i in (1, 2)]
                rows[1]["utterances"][0]["emotion"] = "Mad"
                if split != "test":
                    rows[0]["utterances"][0]["emotion"] = "Sad"
                write_jsonl(
                    root / f"{split}.jsonl",
                    rows,
                )
            output = root / "extracted.jsonl"
            counts = extract(root, output)
            self.assertEqual(counts["records"], 1)
            self.assertEqual(counts["units"], 2)
            self.assertEqual(counts["duplicate"], 5)
            records = read_jsonl(output)
            self.assertEqual(
                [r["source"]["record_id"] for r in records],
                ["test-1"],
            )
            self.assertEqual(records[0]["source"]["dataset"], "emorynlp")
            self.assertEqual(records[0]["kind"], "dialogue")
            for record in records:
                self.assertEqual(record["source_split"], record["source"]["record_id"].split("-")[0])
                self.assertEqual([u["text"] for u in record["units"]], ["  Hello!  ", "Hello!"])
                self.assertEqual([u["speaker_id"] for u in record["units"]], ["Rachel Green", "Phoebe Buffay"])
                self.assertEqual([u["original_labels"] for u in record["units"]], [["Joyful"], ["Neutral"]])
                self.assertEqual(
                    [u["utterance_id"] for u in record["units"]],
                    [f'{record["source"]["record_id"]}_u002', f'{record["source"]["record_id"]}_u004'],
                )

    def test_key_distinguishes_speakers_text_and_turn_order(self):
        original = clean_record(scene())
        different_speaker = deepcopy(original)
        different_speaker["units"][0]["speaker_id"] = "Monica Geller"
        different_text = deepcopy(original)
        different_text["units"][0]["text"] = "Goodbye!"
        reversed_turns = {**original, "units": original["units"][::-1]}
        keys = {
            dialogue_key(record)
            for record in (original, different_speaker, different_text, reversed_turns)
        }
        self.assertEqual(len(keys), 4)


if __name__ == "__main__":
    unittest.main()
