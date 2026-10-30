"""Check source-specific import and pending workflows against one contract."""

from copy import deepcopy
import contextlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from data.short_text.annotation_decisions import main as import_main, save_decisions
from data.short_text.annotation_inspect import read_decisions, read_jsonl
from data.sources.goemotions.short_text.import_annotations import import_official_labels
from data.short_text.annotation_pending import collect_pending
from data.sources.synthetic_short_text_zh.short_text import verify


class SourceAnnotationTest(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.prepared = self.root / "prepared.jsonl"
        self.output = self.root / "annotations.jsonl"
        self.batch = self.root / "batch.jsonl"

    def write(self, path: Path, rows: list[dict]) -> None:
        path.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")

    def rows(self, dataset: str) -> list[dict]:
        return [{"text": f"Text {n}", "source": {"dataset": dataset, "record_id": str(n)}} for n in (1, 2)]

    def decision(self, prepared: dict) -> dict:
        return {
            **deepcopy(prepared), "labels": ["joy"], "taxonomy_version": "fine", "verified": False,
            "labeler": {"kind": "llm", "model": "test-model", "reasoning": "test"}, "evidence": "Text evidence.",
        }

    def official(self) -> tuple:
        return ["joy", "neutral"], {
            "train": [{"id": "1", "text": "Text 1", "labels": [0, 1]}, {"id": "2", "text": "Text 2", "labels": [1]}],
            "dev": [], "test": [],
        }

    def test_official_import_repeats_without_replacing_manual_revision(self) -> None:
        rows = self.rows("goemotions")
        self.write(self.prepared, rows)
        with patch("data.sources.goemotions.short_text.import_annotations.load_splits", return_value=self.official()), contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(import_official_labels(self.prepared, self.output), (2, 0))
            before = self.output.read_bytes()
            self.assertEqual(import_official_labels(self.prepared, self.output), (0, 2))
            self.assertEqual(self.output.read_bytes(), before)
            decisions = read_decisions(self.output, "goemotions")
            self.assertEqual(decisions[("1", "Text 1", "fine")][-1]["labels"], ["joy"])
            self.assertFalse(decisions[("1", "Text 1", "fine")][-1]["verified"])
            correction = {**decisions[("1", "Text 1", "fine")][-1], "labels": ["sadness"]}
            save_decisions("goemotions", [correction], self.prepared, self.output, mode="revise", change_reason="Manual correction")
            revised = self.output.read_bytes()
            with self.assertRaisesRegex(ValueError, "Conflicting"):
                import_official_labels(self.prepared, self.output)
            self.assertEqual(self.output.read_bytes(), revised)

    def test_official_import_rejects_same_id_with_changed_text(self) -> None:
        rows = self.rows("goemotions")
        rows[1]["text"] = "Text changed since official annotation"
        self.write(self.prepared, rows)
        with patch("data.sources.goemotions.short_text.import_annotations.load_splits", return_value=self.official()):
            with self.assertRaisesRegex(ValueError, "officially annotated text"):
                import_official_labels(self.prepared, self.output)
        self.assertFalse(self.output.exists())

    def test_official_import_keeps_other_texts_versions_and_legacy_bytes(self) -> None:
        rows = self.rows("goemotions")
        self.write(self.prepared, rows)
        legacy = {**self.decision(rows[0]), "labels": ["joy"], "verified": True,
                  "labeler": {"kind": "human", "model": None, "reasoning": None}}
        del legacy["evidence"]
        self.write(self.output, [legacy, {**legacy, "text": "An old text", "labels": ["sadness"]},
                                 {**legacy, "taxonomy_version": "other", "labels": ["other-label"]}])
        before = self.output.read_bytes()
        with patch("data.sources.goemotions.short_text.import_annotations.load_splits", return_value=self.official()), contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(import_official_labels(self.prepared, self.output), (1, 1))
            self.assertTrue(self.output.read_bytes().startswith(before))
            saved = self.output.read_bytes()
            self.assertEqual(import_official_labels(self.prepared, self.output), (0, 2))
            self.assertEqual(self.output.read_bytes(), saved)
        decisions = read_decisions(self.output, "goemotions")
        self.assertEqual(decisions[("1", "Text 1", "fine")][-1], legacy)
        self.assertEqual(decisions[("2", "Text 2", "fine")][-1]["change_reason"], "匯入 GoEmotions 官方標籤")
        self.assertFalse(decisions[("2", "Text 2", "fine")][-1]["verified"])

    def test_official_import_does_not_grant_or_revoke_project_review(self) -> None:
        self.write(self.prepared, self.rows("goemotions"))
        with patch("data.sources.goemotions.short_text.import_annotations.load_splits", return_value=self.official()), contextlib.redirect_stdout(io.StringIO()):
            import_official_labels(self.prepared, self.output)
            pending = self.root / "pending.jsonl"
            labeler = {"kind": "llm", "model": "new-model", "reasoning": None}
            self.assertEqual(collect_pending("goemotions", self.prepared, self.output, pending, labeler=labeler)["relabel"], 2)
            row = read_decisions(self.output, "goemotions")[("1", "Text 1", "fine")][-1]
            save_decisions("goemotions", [{**row, "verified": True}], self.prepared, self.output, mode="confirm", change_reason="Reviewed against project taxonomy")
            before = self.output.read_bytes()
            self.assertEqual(import_official_labels(self.prepared, self.output), (0, 2))
            self.assertEqual(self.output.read_bytes(), before)
            report = collect_pending("goemotions", self.prepared, self.output, pending, labeler=labeler)
            self.assertEqual((report["verified"], report["relabel"]), (1, 1))

    def save_synthetic_batch(self, **kwargs):
        return save_decisions("synthetic_short_text_zh", read_jsonl(self.batch), self.prepared, self.output, **kwargs)

    def test_synthetic_formal_confirmation_metadata(self) -> None:
        rows = self.rows("synthetic_short_text_zh")
        self.write(self.prepared, rows)
        decision = self.decision(rows[0])
        self.write(self.batch, [decision])
        self.save_synthetic_batch()
        decision.update(verified=True, recorded_at="2000-01-01T00:00:00Z")
        self.write(self.batch, [decision])
        self.assertEqual(self.save_synthetic_batch(mode="confirm", change_reason="Human checked"), (1, 0))
        saved = read_decisions(self.output, "synthetic_short_text_zh")[("1", "Text 1", "fine")][-1]
        self.assertEqual(saved["change_reason"], "Human checked")
        self.assertNotEqual(saved["recorded_at"], decision["recorded_at"])
        self.assertEqual(self.save_synthetic_batch(mode="confirm", change_reason="Human checked"), (0, 1))

    def test_synthetic_formal_partial_batch_and_stale_text(self) -> None:
        rows = self.rows("synthetic_short_text_zh")
        self.write(self.prepared, rows)
        self.write(self.batch, [self.decision(rows[0])])
        self.assertEqual(self.save_synthetic_batch(), (1, 0))
        original = self.output.read_bytes()
        self.assertEqual(self.save_synthetic_batch(), (0, 1))
        rows[0]["text"] = "New prepared text"
        self.write(self.prepared, rows)
        with self.assertRaisesRegex(ValueError, "batch text differs"):
            self.save_synthetic_batch()
        self.assertEqual(self.output.read_bytes(), original)

    def test_synthetic_rejects_compact_or_missing_text_without_rewriting_batch(self) -> None:
        rows = self.rows("synthetic_short_text_zh")
        self.write(self.prepared, rows)
        decision = self.decision(rows[0])
        missing_text = {k: v for k, v in decision.items() if k != "text"}
        compact = {k: v for k, v in decision.items() if k != "source"}
        compact["record_id"] = "1"
        for invalid in (missing_text, compact):
            self.write(self.batch, [invalid])
            original = self.batch.read_bytes()
            with self.assertRaisesRegex(ValueError, "expected fields"):
                self.save_synthetic_batch()
            self.assertFalse(self.output.exists())
            self.assertEqual(self.batch.read_bytes(), original)

    def test_ptt_pending_is_rebuilt_from_latest_formal_decisions(self) -> None:
        rows = self.rows("ptt")
        self.write(self.prepared, rows)
        pending = self.root / "pending.jsonl"
        def pending_counts():
            report = collect_pending("ptt", self.prepared, self.output, pending)
            return report["total"], report["new"], report["changed"]
        self.assertEqual(pending_counts(), (2, 2, 0))
        self.write(self.batch, [self.decision(rows[0])])
        argv = ["annotation_decisions", "ptt", str(self.batch), "--prepared", str(self.prepared), "--output", str(self.output)]
        with patch.object(sys, "argv", argv), contextlib.redirect_stdout(io.StringIO()):
            import_main()
        pending.write_text("stale worklist", encoding="utf-8")
        self.assertEqual(pending_counts(), (2, 1, 0))
        self.assertEqual(json.loads(pending.read_text())["source"]["record_id"], "2")
        confirmed = {**self.decision(rows[0]), "verified": True}
        save_decisions("ptt", [confirmed], self.prepared, self.output, mode="confirm", change_reason="Human reviewed")
        self.assertEqual(pending_counts(), (2, 1, 0))
        rows[0]["text"] = "Changed after annotation"
        self.write(self.prepared, rows)
        self.assertEqual(pending_counts(), (2, 1, 1))

    def test_synthetic_report_is_read_only_with_partial_or_missing_decisions(self) -> None:
        dataset = "synthetic_short_text_zh"
        rows = self.rows(dataset)
        self.write(self.prepared, rows)
        raw = self.root / "raw"
        raw.mkdir()
        self.write(raw / "batch_01.jsonl", [{"record_id": str(n), "text": f"Text {n}", "seed_label": "joy"} for n in (1, 2)])
        for annotated in (False, True):
            if annotated:
                save_decisions(dataset, [self.decision(rows[0])], self.prepared, self.output)
            before = {str(p): p.read_bytes() for p in self.root.rglob("*") if p.is_file()}
            with patch.object(verify, "PREPARED_PATH", self.prepared), patch.object(verify, "BATCHES_DIR", raw), patch.object(sys, "argv", ["verify", "--annotations", str(self.output)]), contextlib.redirect_stdout(io.StringIO()) as stdout:
                verify.main()
            self.assertIn(f"Aligned annotations: {int(annotated)}/2", stdout.getvalue())
            after = {str(p): p.read_bytes() for p in self.root.rglob("*") if p.is_file()}
            self.assertEqual(before, after)


if __name__ == "__main__":
    unittest.main()
