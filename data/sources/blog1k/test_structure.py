"""Check Blog-1K sentence boundaries, source IDs, and source alignment."""

import csv
import gzip
import tempfile
import unittest
from pathlib import Path

from utils.jsonl import read_jsonl

from .extract import extract
from .structure import sentence_spans, structure


class SentenceTests(unittest.TestCase):
    def test_punctuation_and_abbreviations(self):
        cases = {
            "i miss her... but I'll see her soon.": [
                "i miss her...",
                "but I'll see her soon.",
            ],
            "haha.. happy birthday.": ["haha..", "happy birthday."],
            "Mr. Lee met Dr. Wu. i smiled!?! She smiled too.": [
                "Mr. Lee met Dr. Wu.",
                "i smiled!?!",
                "She smiled too.",
            ],
            'She said, "I am fine." I agreed.': [
                'She said, "I am fine."',
                "I agreed.",
            ],
            "The U.S. team scored 3.5 points. We won! :) Finally": [
                "The U.S. team scored 3.5 points.",
                "We won! :)",
                "Finally",
            ],
            "thank him.. =).. ahh~.. kewl..": [
                "thank him.. =)..",
                "ahh~..",
                "kewl..",
            ],
            "No punctuation here": ["No punctuation here"],
        }
        for text, expected in cases.items():
            with self.subTest(text=text):
                spans = sentence_spans(text)
                self.assertEqual([text[start:end] for start, end in spans], expected)


class StructureTests(unittest.TestCase):
    def test_articles_keep_raw_text_and_source_order(self):
        with tempfile.TemporaryDirectory() as directory:
            raw = Path(directory) / "blog1000.csv.gz"
            output = Path(directory) / "structured"
            rows = [
                ["12", "  Mr. Lee left.&nbsp;i cried... but stayed.  ", "train"],
                ["12", "haha.. happy birthday.", "validation"],
                ["34", "haha.. happy birthday.", "test"],
                ["12", "Last train article.", "train"],
            ]
            with gzip.open(raw, "wt", encoding="utf-8", newline="") as file:
                writer = csv.writer(file)
                writer.writerow(["id", "text", "split"])
                writer.writerows(rows)

            self.assertEqual(structure(raw, output), {"records": 4, "units": 8})
            articles = [
                article
                for split in ("train", "dev", "test")
                for article in read_jsonl(output / f"{split}.jsonl")
            ]
            self.assertEqual(
                [article["source"]["record_id"] for article in articles],
                ["12/row-000001", "12/row-000004", "12/row-000002", "34/row-000003"],
            )
            self.assertEqual(
                [article["source_split"] for article in articles],
                ["train", "train", "dev", "test"],
            )
            self.assertEqual(articles[0]["raw_text"], rows[0][1])
            self.assertEqual(articles[0]["text"], "Mr. Lee left. i cried... but stayed.")
            self.assertEqual(articles[0]["author_id"], "12")
            self.assertEqual(articles[0]["source_row"], 1)
            self.assertEqual(articles[0]["kind"], "article")
            self.assertEqual(len(articles), 4)  # No deduplication in structure.
            for article in articles:
                text = article["text"]
                for unit in article["units"]:
                    self.assertEqual(text[unit["start"] : unit["end"]], unit["text"])
                    self.assertIsNone(unit["speaker_id"])
                    self.assertEqual(unit["original_labels"], [])

    def test_invalid_source_split_does_not_write_output(self):
        with tempfile.TemporaryDirectory() as directory:
            raw = Path(directory) / "blog1000.csv.gz"
            output = Path(directory) / "structured"
            with gzip.open(raw, "wt", encoding="utf-8", newline="") as file:
                writer = csv.writer(file)
                writer.writerow(["id", "text", "split"])
                writer.writerow(["12", "One article.", "train"])
                writer.writerow(["12", "Another article.", "other"])
            with self.assertRaisesRegex(ValueError, "row 2: invalid split"):
                structure(raw, output)
            self.assertFalse(output.exists())

    def test_extraction_keeps_split_priority_and_source_order(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            raw = root / "blog1000.csv.gz"
            rows = [
                ["1", "Same text. urlLink", "train"],
                ["2", "Dev first.", "validation"],
                ["3", "Same text.", "test"],
                ["4", "Same text.", "validation"],
                ["5", "Test second.", "test"],
                ["6", "Train first.", "train"],
                ["7", "Train second.", "train"],
                ["8", "Same text.", "test"],
                ["9", "urlLink", "train"],
            ]
            with gzip.open(raw, "wt", encoding="utf-8", newline="") as file:
                writer = csv.writer(file)
                writer.writerow(["id", "text", "split"])
                writer.writerows(rows)
            structure(raw, root / "structured")
            counts = extract(root / "structured", root / "extracted.jsonl")
            self.assertEqual(counts["duplicate"], 3)
            self.assertEqual(counts["skipped"], 1)
            records = read_jsonl(root / "extracted.jsonl")
            self.assertEqual(
                [r["source"]["record_id"] for r in records],
                ["3/row-000003", "5/row-000005", "2/row-000002",
                 "6/row-000006", "7/row-000007"],
            )


if __name__ == "__main__":
    unittest.main()
