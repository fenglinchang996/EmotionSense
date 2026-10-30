"""Check source discovery and annotation validation in task directories."""

import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest

from data.short_text.annotation_inspect import inspect_dataset
from tasks.short_text.merge import merge_annotations


class MergeTaskLayoutTest(unittest.TestCase):
    def write_source(self, sources: Path, dataset: str, *, annotated: bool = True) -> dict:
        task_dir = sources / dataset / "short_text"
        task_dir.mkdir(parents=True)
        prepared = {
            "text": f"I am happy, {dataset}!",
            "source": {"dataset": dataset, "record_id": "001"},
            "source_split": "test",
        }
        (task_dir / "prepared.jsonl").write_text(json.dumps(prepared) + "\n", encoding="utf-8")
        decision = {
            "text": prepared["text"],
            "source": prepared["source"],
            "labels": ["joy"],
            "taxonomy_version": "fine",
            "verified": True,
            "labeler": {"kind": "human", "model": None, "reasoning": None},
        }
        if annotated:
            (task_dir / "annotations.jsonl").write_text(json.dumps(decision) + "\n", encoding="utf-8")
        return {**decision, "source_split": prepared["source_split"]}

    def test_merges_short_text_sources_and_preserves_provenance(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            sources = Path(directory) / "sources"
            expected = [self.write_source(sources, name) for name in ("alpha", "beta")]
            # A different task's data must not enter short-text validation or merging.
            long_text = sources / "alpha" / "long_text"
            long_text.mkdir()
            (long_text / "prepared.jsonl").write_text('{"units": []}\n', encoding="utf-8")
            output = Path(directory) / "merged.jsonl"
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(merge_annotations(sources, output), 2)
            self.assertEqual([json.loads(line) for line in output.read_text().splitlines()], expected)
            self.assertEqual(inspect_dataset("alpha", sources)["annotations_count"], 1)

    def test_missing_annotation_still_requires_explicit_skip(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            sources = Path(directory) / "sources"
            self.write_source(sources, "missing", annotated=False)
            expected = self.write_source(sources, "ready")
            output = Path(directory) / "merged.jsonl"
            with self.assertRaises(FileNotFoundError):
                merge_annotations(sources, output)
            self.assertFalse(output.exists())
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(merge_annotations(sources, output, skip_unresolved=True), 1)
            self.assertEqual(json.loads(output.read_text()), expected)


if __name__ == "__main__":
    unittest.main()
