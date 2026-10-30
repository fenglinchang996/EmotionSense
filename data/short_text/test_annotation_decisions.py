"""Exercise decision lifecycle guarantees against real JSONL files."""

from copy import deepcopy
import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from data.short_text.annotation_decisions import save_decisions
from data.short_text.annotation_inspect import inspect_dataset, read_decisions, same_decision
from tasks.short_text.merge import merge_annotations


class DecisionLifecycleTest(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.sources = Path(self.temp.name) / "sources"
        self.task = self.sources / "example" / "short_text"
        self.task.mkdir(parents=True)
        self.prepared = self.task / "prepared.jsonl"
        self.output = self.task / "annotations.jsonl"
        self.prepared_rows = [
            {"text": f"Text {n}", "source": {"dataset": "example", "record_id": str(n)}}
            for n in range(1, 4)
        ]
        self.write_prepared()

    def write_prepared(self) -> None:
        self.prepared.write_text("".join(json.dumps(row) + "\n" for row in self.prepared_rows), encoding="utf-8")

    def decision(self, record_id: int = 1) -> dict:
        return {
            **deepcopy(self.prepared_rows[record_id - 1]),
            "labels": ["joy", "surprise"],
            "taxonomy_version": "fine",
            "verified": False,
            "evidence": "Explicit expression in this text.",
            "labeler": {"kind": "llm", "model": "test-model", "reasoning": "test"},
        }

    def save(self, rows: list[dict], mode: str = "add") -> tuple[int, int]:
        return save_decisions("example", rows, self.prepared, self.output, mode=mode, change_reason="Test decision change")

    def test_partial_batch_and_repeat_do_not_require_full_coverage(self) -> None:
        row = self.decision()
        self.assertEqual(self.save([row]), (1, 0))
        original = self.output.read_bytes()
        row["labels"].reverse()
        self.assertEqual(self.save([row]), (0, 1))
        self.assertEqual(self.output.read_bytes(), original)
        report = inspect_dataset("example", self.sources)
        self.assertEqual(report["annotations_count"], 1)
        self.assertEqual(report["missing_ids"], ["2", "3"])

    def test_conflict_leaves_entire_batch_unwritten(self) -> None:
        self.save([self.decision()])
        original = self.output.read_bytes()
        changed = {**self.decision(), "labels": ["sadness"]}
        with self.assertRaisesRegex(ValueError, "Conflicting"):
            self.save([self.decision(2), changed])
        self.assertEqual(self.output.read_bytes(), original)

    def test_explicit_revision_preserves_history_and_merge_uses_latest(self) -> None:
        old = self.decision()
        self.save([old])
        original = self.output.read_bytes()
        corrected = {**old, "labels": ["sadness"], "evidence": "Corrected explanation."}
        self.assertEqual(self.save([corrected], "revise"), (1, 0))
        self.assertTrue(self.output.read_bytes().startswith(original))
        self.assertTrue(all(same_decision(a, b) for a, b in zip(read_decisions(self.output, "example")[("1", "Text 1", "fine")], [old, corrected], strict=True)))
        merged = self.task / "merged.jsonl"
        with contextlib.redirect_stdout(io.StringIO()):
            merge_annotations(self.sources, merged, skip_unresolved=True)
        self.assertEqual(json.loads(merged.read_text())["labels"], ["sadness"])

    def test_confirmation_only_changes_verified_and_is_repeatable(self) -> None:
        old = self.decision()
        self.save([old])
        confirmed = {**old, "verified": True}
        self.assertEqual(self.save([confirmed], "confirm"), (1, 0))
        self.assertEqual(self.save([confirmed], "confirm"), (0, 1))
        latest = read_decisions(self.output, "example")[("1", "Text 1", "fine")][-1]
        self.assertEqual(latest["labeler"], old["labeler"])
        for changes in ({"labels": ["sadness"]}, {"evidence": "Changed explanation."}, {"labeler": {"kind": "human", "model": None, "reasoning": None}}):
            with self.subTest(changes=changes), self.assertRaisesRegex(ValueError, "only set verified"):
                self.save([{**confirmed, **changes}], "confirm")

    def test_verified_answer_cannot_be_downgraded_by_revision(self) -> None:
        old = {**self.decision(), "verified": True}
        self.save([old])
        correction = {**old, "labels": ["sadness"], "verified": False}
        original = self.output.read_bytes()
        with self.assertRaisesRegex(ValueError, "human confirmation"):
            self.save([correction], "revise")
        self.assertEqual(self.output.read_bytes(), original)
        correction.update(verified=True, labeler={"kind": "human", "model": None, "reasoning": None})
        self.assertEqual(self.save([correction], "revise"), (1, 0))

    def test_changed_text_requires_matching_new_annotation(self) -> None:
        old = self.decision()
        self.save([old])
        original = self.output.read_bytes()
        self.prepared_rows[0]["text"] = "Changed source text"
        self.write_prepared()
        with self.assertRaisesRegex(ValueError, "batch text differs"):
            self.save([old])
        self.assertEqual(self.output.read_bytes(), original)
        self.assertEqual(inspect_dataset("example", self.sources)["changed_ids"], ["1"])
        self.assertEqual(self.save([self.decision()]), (1, 0))
        self.prepared_rows[0]["text"] = old["text"]
        self.write_prepared()
        self.assertEqual(inspect_dataset("example", self.sources)["changed_ids"], [])
        self.assertEqual(self.save([old]), (0, 1))

    def test_removed_record_is_history_and_cannot_accept_a_batch(self) -> None:
        old = self.decision(3)
        self.save([old])
        self.prepared_rows.pop()
        self.write_prepared()
        self.assertEqual(inspect_dataset("example", self.sources)["historical_absent_ids"], 1)
        with self.assertRaisesRegex(ValueError, "not present"):
            self.save([old])

    def test_invalid_batch_does_not_create_or_change_formal_file(self) -> None:
        for invalid in (
            {**self.decision(2), "labels": ["neutral", "joy"]},
            {**self.decision(2), "labels": ["not-a-label"]},
            {**self.decision(2), "source_split": "train"},
        ):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                self.save([self.decision(), invalid])
            self.assertFalse(self.output.exists())
        with self.assertRaisesRegex(ValueError, "duplicate record_id"):
            self.save([self.decision(), self.decision()])
        self.assertFalse(self.output.exists())

    def test_missing_is_reported_separately_from_invalid(self) -> None:
        self.assertEqual(inspect_dataset("example", self.sources)["missing_ids"], ["1", "2", "3"])
        self.output.write_text("", encoding="utf-8")
        self.assertEqual(inspect_dataset("example", self.sources)["annotations_count"], 0)
        self.output.write_text('{"broken": true}\n', encoding="utf-8")
        with self.assertRaises(ValueError):
            inspect_dataset("example", self.sources)

    def test_failed_atomic_replace_preserves_original(self) -> None:
        self.save([self.decision()])
        original = self.output.read_bytes()
        with patch("data.short_text.annotation_decisions.os.replace", side_effect=OSError("disk error")):
            with self.assertRaises(OSError):
                self.save([self.decision(2)])
        self.assertEqual(self.output.read_bytes(), original)
        self.assertEqual(list(self.task.glob("*.part")), [])

    def test_confirmation_requires_existing_same_text(self) -> None:
        for mode in ("confirm",):
            with self.subTest(mode=mode, change_reason="Test decision change"), self.assertRaisesRegex(ValueError, "requires an existing"):
                self.save([{**self.decision(), "verified": True}], mode)
        self.assertFalse(self.output.exists())


if __name__ == "__main__":
    unittest.main()
