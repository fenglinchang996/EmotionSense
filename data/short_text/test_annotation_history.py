"""Verify exact-text history, timestamp selection and pre-inference filtering."""

import contextlib
from datetime import datetime, timezone
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from data.short_text.annotation_decisions import save_decisions
from data.short_text.annotation_inspect import TAXONOMY_PATH, inspect_dataset, read_decisions
from data.short_text.annotation_pending import collect_pending, main as pending_main
from tasks.short_text.merge import merge_annotations


class AnnotationHistoryTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.sources = self.root / "sources"
        self.task = self.sources / "example" / "short_text"
        self.task.mkdir(parents=True)
        self.prepared = self.task / "prepared.jsonl"
        self.output = self.task / "annotations.jsonl"
        self.pending = self.task / "pending.jsonl"
        self.model = {"kind": "llm", "model": "model-A", "reasoning": "medium"}
        self.row = {"text": "Text A", "source": {"dataset": "example", "record_id": "1"}}
        self.answer = {**self.row, "taxonomy_version": "fine", "labels": ["joy"],
                       "labeler": self.model, "evidence": "Evidence A", "verified": False}
        self.write(self.prepared, [self.row])

    def write(self, path, rows):
        path.write_text("".join(json.dumps(row) + "\n" for row in rows))

    def history(self, text="Text A", version="fine"):
        return read_decisions(self.output, "example")[("1", text, version)]

    def save(self, rows, **kwargs):
        return save_decisions("example", rows, self.prepared, self.output, **kwargs)

    def queue(self, **kwargs):
        return collect_pending("example", self.prepared, self.output, self.pending, **kwargs)

    def test_timestamp_and_reason_do_not_create_revisions(self):
        self.save([{**self.answer, "recorded_at": "2999-01-01T00:00:00Z"}])
        saved = self.history()[-1]
        self.assertNotEqual(saved["recorded_at"], "2999-01-01T00:00:00Z")
        self.assertTrue(saved["change_reason"])
        before = self.output.read_bytes()
        self.assertEqual(self.save([{**saved, "recorded_at": "2000-01-01T00:00:00Z", "change_reason": "Another run"}]), (0, 1))
        self.assertEqual(self.output.read_bytes(), before)

    def test_clock_rollback_and_equal_times_are_monotonic(self):
        self.write(self.output, [{**self.answer, "recorded_at": "2099-01-01T00:00:00.000000Z", "change_reason": "Initial"}])
        with patch("data.short_text.annotation_decisions.datetime") as clock:
            clock.now.return_value = datetime(2000, 1, 1, tzinfo=timezone.utc)
            self.save([{**self.answer, "labels": ["sadness"]}], mode="revise", change_reason="Correction")
            self.save([self.answer], mode="revise", change_reason="Return to first answer")
        history = self.history()
        self.assertEqual([r["recorded_at"] for r in history], [f"2099-01-01T00:00:00.00000{n}Z" for n in range(3)])
        self.assertEqual(history[-1]["labels"], ["joy"])

    def test_timestamp_wins_over_file_order_and_legacy(self):
        newer = {**self.answer, "labels": ["sadness"], "recorded_at": "2026-10-30T12:00:00Z", "change_reason": "Revised"}
        older = {**self.answer, "recorded_at": "2026-10-29T12:00:00Z", "change_reason": "Initial"}
        self.write(self.output, [newer, older, self.answer])
        self.assertEqual(self.history()[-1], newer)
        merged = self.root / "merged.jsonl"
        with contextlib.redirect_stdout(io.StringIO()):
            merge_annotations(self.sources, merged)
        self.assertEqual(json.loads(merged.read_text()), newer)

    def test_legacy_order_and_bytes_are_preserved(self):
        corrected = {**self.answer, "labels": ["sadness"]}
        self.write(self.output, [self.answer, corrected])
        before = self.output.read_bytes()
        self.assertEqual(self.history()[-1], corrected)
        self.save([self.answer], mode="revise", change_reason="Correction")
        self.assertTrue(self.output.read_bytes().startswith(before))
        self.assertNotIn("recorded_at", self.history()[0])
        self.assertNotIn("change_reason", self.history()[1])

    def test_text_reversion_reuses_exact_history_and_version(self):
        self.save([self.answer])
        self.write(self.prepared, [{**self.row, "text": "Text B"}])
        self.assertEqual(self.queue()["changed"], 1)
        self.save([{**self.answer, "text": "Text B", "labels": ["sadness"]}])
        self.write(self.prepared, [self.row])
        self.assertEqual(self.queue(labeler=self.model)["same_labeler"], 1)
        self.assertEqual(inspect_dataset("example", self.sources)["annotations_count"], 1)
        merged = self.root / "merged.jsonl"
        with contextlib.redirect_stdout(io.StringIO()):
            merge_annotations(self.sources, merged)
        self.assertEqual(json.loads(merged.read_text())["labels"], ["joy"])
        self.assertEqual(self.save([self.answer]), (0, 1))
        self.write(self.prepared, [{**self.row, "text": "Text A "}])
        self.assertEqual(self.queue()["changed"], 1)

    def test_model_and_reasoning_selection_happen_before_inference(self):
        self.save([self.answer])
        self.assertEqual(self.queue(labeler=self.model)["same_labeler"], 1)
        self.assertEqual(self.pending.read_text(), "")
        self.assertEqual(self.queue(labeler={**self.model, "model": "model-B"})["relabel"], 1)
        self.assertEqual(json.loads(self.pending.read_text()), self.row)
        self.assertEqual(self.queue(labeler={**self.model, "reasoning": "high"})["relabel"], 1)
        self.assertEqual(self.queue(labeler=self.model, force=True)["relabel"], 1)
        self.assertEqual(self.queue()["covered"], 1)

    def test_same_labels_with_new_model_are_a_new_decision(self):
        self.save([self.answer])
        changed = {**self.answer, "labeler": {**self.model, "model": "model-B"}}
        self.save([changed], mode="revise", change_reason="Switch model")
        self.assertEqual(len(self.history()), 2)
        self.assertEqual(self.queue(labeler=changed["labeler"])["same_labeler"], 1)
        self.assertEqual(self.queue(labeler=self.model)["relabel"], 1)

    def test_taxonomy_versions_are_isolated_for_selection_save_and_merge(self):
        self.save([self.answer])
        self.assertEqual(self.queue(labeler=self.model, taxonomy_version="fine-v2", taxonomy_path=TAXONOMY_PATH)["new"], 1)
        other = {**self.answer, "taxonomy_version": "fine-v2", "labels": ["sadness"]}
        with self.assertRaisesRegex(ValueError, "requires --taxonomy"):
            self.save([other], taxonomy_version="fine-v2")
        # This fixture intentionally reuses the label set under a second version.
        self.save([other], taxonomy_version="fine-v2", taxonomy_path=TAXONOMY_PATH)
        self.assertEqual(self.queue(labeler=self.model, taxonomy_version="fine-v2", taxonomy_path=TAXONOMY_PATH)["same_labeler"], 1)
        self.assertEqual(self.history()[-1]["labels"], ["joy"])
        self.assertEqual(self.history(version="fine-v2")[-1]["labels"], ["sadness"])
        merged = self.root / "merged.jsonl"
        with contextlib.redirect_stdout(io.StringIO()):
            merge_annotations(self.sources, merged)
        self.assertEqual(json.loads(merged.read_text())["labels"], ["joy"])

    def test_other_version_alone_cannot_satisfy_fine_merge(self):
        self.write(self.output, [{**self.answer, "taxonomy_version": "other", "labels": ["other-label"]}])
        self.assertEqual(self.queue(labeler=self.model)["new"], 1)
        self.assertEqual(inspect_dataset("example", self.sources)["missing_ids"], ["1"])
        with self.assertRaisesRegex(ValueError, "unaligned"):
            merge_annotations(self.sources, self.root / "merged.jsonl")

    def test_confirmation_protects_against_model_selection(self):
        self.save([self.answer])
        with self.assertRaisesRegex(ValueError, "requires change_reason"):
            self.save([{**self.answer, "verified": True}], mode="confirm")
        self.save([{**self.answer, "verified": True}], mode="confirm", change_reason="Human checked")
        self.assertEqual(self.history()[-1]["labeler"], self.model)
        self.assertEqual(len(self.history()), 2)
        self.assertEqual(self.queue(labeler={**self.model, "model": "B"}, force=True)["verified"], 1)
        self.assertEqual(self.pending.read_text(), "")
        self.assertEqual(self.queue(labeler=self.model, taxonomy_version="new", taxonomy_path=TAXONOMY_PATH)["new"], 1)

    def test_relabel_batch_can_include_new_records(self):
        self.save([self.answer])
        second = {"text": "Second", "source": {"dataset": "example", "record_id": "2"}}
        self.write(self.prepared, [self.row, second])
        self.assertEqual(self.save([{**self.answer, "labels": ["sadness"]}, {**self.answer, **second}], mode="revise", change_reason="New labeling pass"), (2, 0))

    def test_malformed_metadata_and_timestamp_collisions_fail(self):
        for values in ({"recorded_at": "yesterday"}, {"recorded_at": "2026-10-30T12:00:00+08:00"}, {"recorded_at": None}, {"change_reason": ""}):
            with self.subTest(values=values):
                self.write(self.output, [{**self.answer, **values}])
                with self.assertRaises(ValueError):
                    read_decisions(self.output, "example")
        self.write(self.output, [
            {**self.answer, "recorded_at": "2026-10-30T12:00:00Z"},
            {**self.answer, "labels": ["sadness"], "recorded_at": "2026-10-30T12:00:00.000000Z"},
        ])
        with self.assertRaisesRegex(ValueError, "duplicate recorded_at"):
            self.queue(labeler=self.model)

    def test_preselection_cli_and_output_guards(self):
        self.save([self.answer])
        argv = ["annotation_pending", "example", "--prepared", str(self.prepared), "--decisions", str(self.output),
                "--output", str(self.pending), "--taxonomy-version", "fine", "--model", "model-A", "--reasoning", "medium"]
        with patch.object(sys, "argv", argv), contextlib.redirect_stdout(io.StringIO()) as stdout:
            pending_main()
        self.assertEqual(json.loads(stdout.getvalue())["same_labeler"], 1)
        for target in (self.prepared, self.output):
            with self.assertRaisesRegex(ValueError, "Output must differ"):
                collect_pending("example", self.prepared, self.output, target)
        with self.assertRaisesRegex(ValueError, "force requires"):
            self.queue(force=True)

    def test_copied_history_reason_cannot_authorize_confirmation_or_revision(self):
        self.save([self.answer], change_reason="Initial annotation")
        saved = self.history()[-1]
        original = self.output.read_bytes()
        for mode, change in (("confirm", {"verified": True}), ("revise", {"labels": ["sadness"]})):
            with self.subTest(mode=mode), self.assertRaisesRegex(ValueError, "via --change-reason"):
                self.save([{**saved, **change}], mode=mode)
            self.assertEqual(self.output.read_bytes(), original)
        self.save([{**saved, "verified": True}], mode="confirm", change_reason="Project review")
        self.assertEqual(self.history()[-1]["change_reason"], "Project review")
        before = self.output.read_bytes()
        self.assertEqual(self.save([self.history()[-1]], mode="confirm"), (0, 1))
        self.assertEqual(self.output.read_bytes(), before)

    def test_pending_preflights_taxonomy_before_replacing_worklist(self):
        self.pending.write_text("Existing worklist")
        with self.assertRaisesRegex(ValueError, "requires --taxonomy"):
            self.queue(taxonomy_version="typo", labeler=self.model)
        taxonomy = self.root / "taxonomy.jsonl"
        invalid_definitions = ([], [{"id": "joy"}], [{"id": "joy", "label_kind": "invalid"}],
                               [{"id": "joy", "label_kind": "emotion"}] * 2)
        for rows in invalid_definitions:
            self.write(taxonomy, rows)
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                self.queue(taxonomy_version="custom", taxonomy_path=taxonomy, labeler=self.model)
            self.assertEqual(self.pending.read_text(), "Existing worklist")
        self.write(taxonomy, [{"id": "joy", "label_kind": "emotion"}])
        self.assertEqual(self.queue(taxonomy_version="custom", taxonomy_path=taxonomy, labeler=self.model)["new"], 1)
        self.save([{**self.answer, "taxonomy_version": "custom"}], taxonomy_version="custom", taxonomy_path=taxonomy)
        self.assertEqual(self.queue(taxonomy_version="custom", taxonomy_path=taxonomy, labeler=self.model)["same_labeler"], 1)

    def test_invalid_existing_labels_are_not_silently_skipped_before_llm(self):
        self.write(self.output, [{**self.answer, "labels": ["invalid"]}])
        with self.assertRaisesRegex(ValueError, "unknown labels"):
            self.queue(labeler=self.model)
        self.assertFalse(self.pending.exists())


if __name__ == "__main__":
    unittest.main()
