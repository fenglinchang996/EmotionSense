"""Check partial integration against the saved run input and batch order."""

import json
import tempfile
import unittest
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch

import data.annotation.integrate as integration
from utils.jsonl import read_jsonl, write_jsonl


class PartialIntegrationTests(unittest.TestCase):
    def test_completed_batches_can_be_integrated_then_extended(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source_dir = root / "data" / "sources" / "example"
            run_dir = source_dir / "annotation_runs" / "sample"
            taxonomy_dir = root / "taxonomy"
            taxonomy_dir.mkdir()
            run_dir.mkdir(parents=True)

            taxonomy = [{"id": "joy", "exclusive": False}]
            (taxonomy_dir / "taxonomy-fine.jsonl").write_text(
                json.dumps(taxonomy[0]) + "\n", encoding="utf-8"
            )
            (run_dir / "taxonomy.json").write_text(
                json.dumps(taxonomy), encoding="utf-8"
            )
            records = [
                {
                    "source": {"dataset": "example", "record_id": str(index)},
                    "kind": "article",
                    "source_split": ("train", "dev", "test")[index % 3],
                    "units": [
                        {"text": f"Article {index}.", "speaker_id": None, "original_labels": []}
                    ],
                }
                for index in range(5)
            ]
            prepared = source_dir / "prepared.jsonl"
            write_jsonl(prepared, records)
            (run_dir / "run.json").write_text(
                json.dumps(
                    {
                        "taxonomy_version": "fine",
                        "prepared_sha256": sha256(prepared.read_bytes()).hexdigest(),
                        "batch_size": 2,
                        "batches": ["batch_0001", "batch_0002", "batch_0003"],
                    }
                ),
                encoding="utf-8",
            )

            def write_candidates(batch_name, batch_records):
                candidates = [
                    {
                        "source": record["source"],
                        "kind": record["kind"],
                        "units": [
                            {
                                "text": unit["text"],
                                "speaker_id": unit["speaker_id"],
                                "llm_labels": ["joy"],
                                "llm_evidence": "Joy is expressed.",
                            }
                            for unit in record["units"]
                        ],
                        "taxonomy_version": "fine",
                        "labeler": {"kind": "llm", "model": "test"},
                        "recorded_at": "2026-01-01T00:00:00Z",
                    }
                    for record in batch_records
                ]
                write_jsonl(run_dir / batch_name / "candidate.jsonl", candidates)

            output = source_dir / "annotations.jsonl"
            output.write_text("previous output\n", encoding="utf-8")

            with (
                patch.object(integration, "ROOT", root),
                patch.object(integration, "task_directory", return_value=source_dir),
            ):
                with self.assertRaisesRegex(ValueError, "No completed candidate batches"):
                    integration.integrate("example", "sample", llm_only=True)
                self.assertEqual(output.read_text(), "previous output\n")

                write_candidates("batch_0001", records[:2])
                write_candidates("batch_0003", records[4:])
                integration.integrate("example", "sample", llm_only=True)
                partial = read_jsonl(output)
                self.assertEqual(
                    [row["source"]["record_id"] for row in partial],
                    ["0", "1", "4"],
                )
                self.assertTrue(all(row["units"][0]["labels"] == ["joy"] for row in partial))

                write_candidates("batch_0002", records[2:4])
                integration.integrate("example", "sample", llm_only=True)
                self.assertEqual(
                    [row["source"]["record_id"] for row in read_jsonl(output)],
                    ["0", "1", "2", "3", "4"],
                )


if __name__ == "__main__":
    unittest.main()
