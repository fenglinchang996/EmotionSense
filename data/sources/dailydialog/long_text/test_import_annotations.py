"""Check complete candidate batches and prepared-first integration."""

from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest

from data.long_text.integrate_annotations import ROOT, integrate, read_jsonl, write_jsonl
from .import_annotations import LABELER, LABEL_MAP, import_annotations


class ImportTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        root = Path(directory.name)
        self.prepared, self.candidates = root / "prepared.jsonl", root / "candidates.jsonl"
        self.batches, self.output = root / "annotations_candidate", root / "annotations.jsonl"
        self.rows = [{"source": {"dataset": "dailydialog", "record_id": "test-000002"},
                      "kind": "dialogue", "source_split": "test",
                      "units": [{"text": f"Utterance {i} .", "speaker_id": None,
                                 "emotion": emotion, "act": "inform"} for i, emotion in enumerate(LABEL_MAP)]}]
        self.write_inputs()

    def write_inputs(self):
        write_jsonl(self.candidates, self.rows)
        prepared = deepcopy(self.rows)
        for row in prepared:
            for unit in row["units"]:
                del unit["emotion"], unit["act"]
        write_jsonl(self.prepared, prepared)

    def run_import(self):
        return import_annotations(self.prepared, self.candidates, self.batches)

    def merge(self, labeler=LABELER):
        return integrate(self.prepared, self.batches, self.output, "fine", labeler, ROOT / "taxonomy/taxonomy-fine.jsonl")

    def first(self):
        return read_jsonl(next(self.batches.glob("*.jsonl")))[0]

    def test_mapping_alignment_and_rerun(self):
        self.assertEqual(self.run_import()["added_records"], 1)
        row = self.first()
        self.assertEqual(row["taxonomy_version"], "fine")
        self.assertEqual(row["labeler"], LABELER)
        self.assertFalse(row["verified"])
        self.assertEqual([d["labels"][0] for d in row["decisions"]], list(LABEL_MAP.values()))
        self.assertTrue(all(set(d) == {"unit_index", "labels"} for d in row["decisions"]))
        self.merge()
        merged = read_jsonl(self.output)[0]
        self.assertEqual(merged["source_split"], "test")
        self.assertNotIn("decisions", merged)
        self.assertEqual([u["labels"][0] for u in merged["units"]], list(LABEL_MAP.values()))
        before = {p: (p.read_bytes(), p.stat().st_mtime_ns) for p in self.batches.glob("*.jsonl")}
        saved = (self.output.read_bytes(), self.output.stat().st_mtime_ns)
        self.assertEqual(self.run_import()["added_records"], 0)
        self.merge()
        self.assertEqual(before, {p: (p.read_bytes(), p.stat().st_mtime_ns) for p in self.batches.glob("*.jsonl")})
        self.assertEqual(saved, (self.output.read_bytes(), self.output.stat().st_mtime_ns))

    def test_complete_record_revision_and_labeler_selection(self):
        self.run_import()
        revised = deepcopy(self.first())
        revised.update(recorded_at="2090-01-01T00:00:00Z", verified=True, change_reason="人工修訂整筆")
        revised["decisions"][0]["labels"] = ["joy"]
        write_jsonl(self.batches / "000-revised.jsonl", [revised])
        llm = deepcopy(revised)
        llm.update(labeler={"kind": "llm", "model": "example", "reasoning": None}, recorded_at="2091-01-01T00:00:00Z")
        for d in llm["decisions"]:
            d["evidence"] = "Example evidence"
        write_jsonl(self.batches / "lll.jsonl", [llm])
        self.merge()
        self.assertTrue(read_jsonl(self.output)[0]["verified"])
        self.assertEqual(read_jsonl(self.output)[0]["recorded_at"], revised["recorded_at"])
        self.assertEqual(self.run_import()["added_records"], 0)  # Must not reassert old source labels.
        self.merge(llm["labeler"])
        merged = read_jsonl(self.output)[0]
        self.assertEqual(merged["labeler"], llm["labeler"])
        self.assertTrue(all(u["evidence"] == "Example evidence" for u in merged["units"]))
        self.assertEqual(merged["change_reason"], llm["change_reason"])

    def test_a_b_a_keeps_history(self):
        self.run_import()
        original_time = self.first()["recorded_at"]
        self.rows[0]["units"][0]["text"] = "Changed context"
        self.write_inputs()
        self.assertEqual(self.run_import()["added_records"], 1)
        self.rows[0]["units"][0]["text"] = "Utterance 0 ."
        self.write_inputs()
        self.assertEqual(self.run_import()["added_records"], 0)
        self.merge()
        self.assertEqual(read_jsonl(self.output)[0]["recorded_at"], original_time)
        self.assertEqual(len(list(self.batches.glob("*.jsonl"))), 2)

    def test_invalid_batches_do_not_replace_integrated_output(self):
        self.run_import()
        self.merge()
        saved = self.output.read_bytes()
        original = self.first()
        cases = []
        for field in ("labeler", "taxonomy_version", "recorded_at"):
            row = deepcopy(original)
            del row[field]
            cases.append(row)
        partial = deepcopy(original)
        partial["decisions"].pop()
        cases.append(partial)
        conflict = deepcopy(original)
        conflict["decisions"][0]["labels"] = ["joy"]
        cases.append(conflict)
        invalid = deepcopy(original)
        invalid["decisions"][0]["labels"] = ["neutral", "joy"]
        cases.append(invalid)
        for row in cases:
            with self.subTest(row=row):
                write_jsonl(self.batches / "bad.jsonl", [row])
                with self.assertRaises(ValueError):
                    self.merge()
                self.assertEqual(self.output.read_bytes(), saved)
        (self.batches / "bad.jsonl").unlink()
        with self.assertRaises(ValueError):
            self.merge({"kind": "llm", "model": "missing", "reasoning": None})
        self.assertEqual(self.output.read_bytes(), saved)

    def test_mismatched_prepared_blocks_import_and_integration(self):
        self.run_import()
        self.merge()
        saved = self.output.read_bytes()
        row = read_jsonl(self.prepared)[0]
        row["units"].reverse()
        write_jsonl(self.prepared, [row])
        with self.assertRaises(ValueError):
            self.run_import()
        with self.assertRaises(ValueError):
            self.merge()
        self.assertEqual(self.output.read_bytes(), saved)
        self.assertEqual(len(list(self.batches.glob("*.jsonl"))), 1)

    def test_taxonomy_selection_and_prepared_subset(self):
        self.run_import()
        other = deepcopy(self.first())
        other["taxonomy_version"] = "other"
        other["recorded_at"] = "2090-01-01T00:00:00Z"
        write_jsonl(self.batches / "other.jsonl", [other])
        self.merge()
        self.assertEqual(read_jsonl(self.output)[0]["taxonomy_version"], "fine")
        extra = deepcopy(self.rows[0])
        extra["source"]["record_id"] = "train-000003"
        extra["source_split"] = "train"
        extra["units"][0]["text"] = "Other dialogue"
        write_jsonl(self.candidates, self.rows + [extra])
        self.assertEqual(self.run_import()["records"], 1)


if __name__ == "__main__":
    unittest.main()
