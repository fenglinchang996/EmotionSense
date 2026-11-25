"""Check that flattening preserves source scenes without filtering or cleaning."""

import json
import tempfile
import unittest
from pathlib import Path

from utils.jsonl import read_jsonl

from .structure import structure


class StructureTests(unittest.TestCase):
    def test_preserves_scenes_fields_and_order(self):
        with tempfile.TemporaryDirectory() as directory:
            raw = Path(directory) / "raw"
            raw.mkdir()
            output = Path(directory) / "structured"
            scenes = [
                {
                    "scene_id": "s01_e01_c02",
                    "utterances": [
                        {
                            "utterance_id": f"s01_e01_c02_u{number:03d}",
                            "speakers": speakers,
                            "transcript": "  Hi!  ",
                            "tokens": [["Hi", "!"]],
                            "emotion": "Joyful",
                            "extra": {"note": "保留"},
                        }
                        for number, speakers in (
                            (2, ["Rachel Green"]),
                            (4, ["Rachel Green", "Phoebe Buffay"]),
                            (5, ["#ALL#"]),
                        )
                    ],
                    "extra": "scene metadata",
                },
                {"scene_id": "s01_e02_c01", "utterances": []},
            ]
            for split in ("trn", "dev", "tst"):
                data = {
                    "season_id": split,
                    "episodes": [
                        {"episode_id": "s01_e01", "scenes": scenes[:1]},
                        {"episode_id": "s01_e02", "scenes": scenes[1:]},
                    ],
                }
                (raw / f"emotion-detection-{split}.json").write_text(
                    json.dumps(data, ensure_ascii=False), encoding="utf-8"
                )

            report = structure(raw, output)
            for split, target in (("trn", "train"), ("dev", "dev"), ("tst", "test")):
                rows = read_jsonl(output / f"{target}.jsonl")
                self.assertEqual(report[target], {"records": 2, "utterances": 3})
                self.assertEqual([r["episode_id"] for r in rows], ["s01_e01", "s01_e02"])
                for row, scene in zip(rows, scenes, strict=True):
                    self.assertEqual(row["source_split"], target)
                    self.assertEqual(row["season_id"], split)
                    self.assertEqual({key: row[key] for key in scene}, scene)


if __name__ == "__main__":
    unittest.main()
