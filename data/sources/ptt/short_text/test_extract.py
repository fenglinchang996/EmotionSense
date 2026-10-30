"""Check PTT push filtering and stable source positions."""

import json
import tempfile
import unittest
from pathlib import Path

from data.sources.ptt.short_text.extract import collect, only_punctuation_or_numbers


class ExtractPTTTest(unittest.TestCase):
    def test_filter_runs_after_merging_adjacent_pushes(self) -> None:
        pushes = [
            ("開心", "reader"), ("123", "reader"), ("!!!", "reader"),
            ("難過", "reader"), ("https://example.com", "reader"),
            ("!!!", "reader"), ("１２３．５", "reader"),
            ("謝謝", "other"), ("=.=", "other"), ("😂", "other"),
        ]
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            article = root / "structured" / "Diary" / "M.123.A.456.json"
            article.parent.mkdir(parents=True)
            article.write_text(
                json.dumps({
                    "board": "Diary",
                    "article_id": "M.123.A.456",
                    "pushes": [
                        {"content": content, "user_id": user, "time": "10/20 12:01"}
                        for content, user in pushes
                    ],
                }, ensure_ascii=False),
                encoding="utf-8",
            )
            output = root / "short-text.jsonl"

            self.assertEqual(collect(root / "structured", output), (1, 10, 0, 1, 2, 2))
            with output.open(encoding="utf-8") as stream:
                rows = [json.loads(line) for line in stream]

        self.assertEqual(
            [row["text"] for row in rows],
            ["開心\n123\n!!!\n難過", "謝謝\n=.=\n😂"],
        )
        self.assertEqual(
            [row["source"]["record_id"].split("/")[2] for row in rows],
            ["push-00000-00003", "push-00007-00009"],
        )

    def test_filter_keeps_letters_and_symbols(self) -> None:
        for text in ("123？", "？！", "１，２．３"):
            self.assertTrue(only_punctuation_or_numbers(text))
        for text in ("好可憐", "=.=", "😂", "A1"):
            self.assertFalse(only_punctuation_or_numbers(text))


if __name__ == "__main__":
    unittest.main()
