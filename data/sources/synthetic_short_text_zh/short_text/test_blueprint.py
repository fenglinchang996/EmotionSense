"""Ensure planned synthetic batches reserve IDs before text generation."""

import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from . import blueprint


class BlueprintReservationTest(unittest.TestCase):
    def test_unfinished_blueprints_and_generated_batches_both_reserve_ids(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            plans, batches = root / "blueprints", root / "batches"
            plans.mkdir()
            batches.mkdir()
            old = plans / "batch_16.jsonl"
            old.write_text(json.dumps({"record_id": "syn-t02-g01-1300"}) + "\n")
            before = old.read_bytes()
            existing = [{"record_id": "syn-t03-g01-1250", "seed_label": "joy", "text": "Existing"}]
            with patch.object(blueprint, "BLUEPRINTS_DIR", plans), patch.object(blueprint, "BATCHES_DIR", batches):
                taxonomy = blueprint.load_taxonomy()
                first = blueprint.generate_expansion_blueprint(taxonomy, existing, ["joy"], 2)
                second = blueprint.generate_expansion_blueprint(taxonomy, existing, ["joy"], 2)
                rows = [json.loads(line) for path in (first, second) for line in path.read_text().splitlines()]
                self.assertEqual([int(row["record_id"].split("-")[-1]) for row in rows], [1301, 1302, 1303, 1304])
                self.assertEqual((first.name, second.name), ("batch_17.jsonl", "batch_18.jsonl"))
                self.assertEqual(old.read_bytes(), before)
                later = blueprint.generate_expansion_blueprint(taxonomy, [{**existing[0], "record_id": "syn-t01-g01-1400"}], ["joy"], 1)
                self.assertTrue(json.loads(later.read_text())["record_id"].endswith("-1401"))


if __name__ == "__main__":
    unittest.main()
