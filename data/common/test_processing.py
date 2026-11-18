"""Check optional deduplication and the prepared validation boundary."""

import tempfile
import unittest
from copy import deepcopy
from pathlib import Path

from utils.jsonl import read_jsonl, write_jsonl

from .processing import prepared_record, run_extract, run_prepare, text_sequence_key


def record(record_id="one"):
    return {
        "source": {"dataset": "example", "record_id": record_id},
        "kind": "dialogue",
        "units": [{"text": " Hello! ", "speaker_id": None, "original_labels": []}],
    }


class ProcessingTests(unittest.TestCase):
    def test_optional_dedup_and_empty_output(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "input.jsonl"
            output = Path(directory) / "output.jsonl"
            rows = [record(), record("two")]
            write_jsonl(path, rows)
            run_extract([path], output, transform=lambda row: row)
            self.assertEqual(read_jsonl(output), rows)
            run_extract(
                [path], output, transform=lambda row: row, dedupe_key=text_sequence_key
            )
            self.assertEqual(read_jsonl(output), rows[:1])
            run_extract([path], output, transform=lambda row: None)
            self.assertEqual(output.read_bytes(), b"")

    def test_text_key_preserves_unit_boundaries_and_order(self):
        keys = [
            text_sequence_key({"units": [{"text": text} for text in texts]})
            for texts in (("a", "bc"), ("ab", "c"), ("bc", "a"), ("abc",))
        ]
        self.assertEqual(len(set(keys)), 4)

    def test_projection_preserves_values_without_split_or_labels(self):
        original = record()
        extra = deepcopy(original)
        extra["topic"] = "greetings"
        extra["source"]["url"] = "example"
        extra["units"][0]["act"] = "inform"
        self.assertEqual(prepared_record(extra), {**original, "source_split": None})
        self.assertIn("act", extra["units"][0])

    def test_invalid_records_do_not_replace_output(self):
        bad_records = []
        for field, value in (
            ("source", {}),
            ("kind", "other"),
            ("source_split", "validation"),
            ("units", []),
        ):
            bad_records.append({**record(), field: value})
        for field, value in (
            ("text", "  "),
            ("speaker_id", 1),
            ("original_labels", "joy"),
            ("original_labels", [1]),
        ):
            bad = record()
            bad["units"][0][field] = value
            bad_records.append(bad)
        missing = record()
        del missing["units"][0]["speaker_id"]
        bad_records.append(missing)
        short = record()
        short["kind"] = "short_text"
        short["units"] *= 2
        bad_records.append(short)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "input.jsonl"
            output = Path(directory) / "prepared.jsonl"
            output.write_bytes(b"existing output\n")
            # The last case has valid fields but repeats a source ID.
            for bad in [*bad_records, record()]:
                with self.subTest(record=bad):
                    write_jsonl(path, [record(), bad])
                    with self.assertRaisesRegex(ValueError, "input.jsonl:2:"):
                        run_prepare(path, output)
                    self.assertEqual(output.read_bytes(), b"existing output\n")


if __name__ == "__main__":
    unittest.main()
