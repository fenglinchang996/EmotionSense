"""Check Blog-1K sentence boundaries, source IDs, and source alignment."""

import csv
import gzip
import tempfile
import unittest
from pathlib import Path

from utils.jsonl import read_jsonl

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
            output = Path(directory) / "articles.jsonl"
            rows = [
                ["12", "  Mr. Lee left.&nbsp;i cried... but stayed.  ", "train"],
                ["12", "haha.. happy birthday.", "validation"],
                ["34", "haha.. happy birthday.", "test"],
            ]
            with gzip.open(raw, "wt", encoding="utf-8", newline="") as file:
                writer = csv.writer(file)
                writer.writerow(["id", "text", "split"])
                writer.writerows(rows)

            self.assertEqual(structure(raw, output), {"records": 3, "units": 7})
            articles = read_jsonl(output)
            self.assertEqual(
                [article["source"]["record_id"] for article in articles],
                ["12/row-000001", "12/row-000002", "34/row-000003"],
            )
            self.assertEqual(
                [article["source_split"] for article in articles],
                ["train", "dev", "test"],
            )
            self.assertEqual(articles[0]["raw_text"], rows[0][1])
            self.assertEqual(articles[0]["text"], "Mr. Lee left. i cried... but stayed.")
            self.assertEqual(articles[0]["author_id"], "12")
            self.assertEqual(articles[0]["source_row"], 1)
            self.assertEqual(articles[0]["kind"], "article")
            self.assertEqual(len(articles), 3)  # No deduplication in structure.
            for article in articles:
                text = article["text"]
                for unit in article["units"]:
                    self.assertEqual(text[unit["start"] : unit["end"]], unit["text"])
                    self.assertIsNone(unit["speaker_id"])
                    self.assertEqual(unit["original_labels"], [])

    def test_invalid_source_split_does_not_write_output(self):
        with tempfile.TemporaryDirectory() as directory:
            raw = Path(directory) / "blog1000.csv.gz"
            output = Path(directory) / "articles.jsonl"
            with gzip.open(raw, "wt", encoding="utf-8", newline="") as file:
                writer = csv.writer(file)
                writer.writerow(["id", "text", "split"])
                writer.writerow(["12", "One article.", "train"])
                writer.writerow(["12", "Another article.", "other"])
            with self.assertRaisesRegex(ValueError, "row 2: invalid split"):
                structure(raw, output)
            self.assertFalse(output.exists())


if __name__ == "__main__":
    unittest.main()
