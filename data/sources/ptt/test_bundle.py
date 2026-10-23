"""Offline checks for PTT board JSONL bundles."""

import json
import tempfile
import unittest
from pathlib import Path

from data.sources.ptt.bundle import bundle_board


class BundleTest(unittest.TestCase):
    def test_bundles_one_article_per_line_in_article_id_order(self):
        with tempfile.TemporaryDirectory() as directory:
            board = Path(directory) / "Diary"
            board.mkdir()
            exports = Path(directory) / "exports"
            records = [
                {"board": "Diary", "article_id": "M.2", "body": "第二篇\n第二行", "pushes": []},
                {"board": "Diary", "article_id": "M.1", "body": "第一篇", "pushes": [{"content": "同意"}]},
            ]
            for record in records:
                (board / f"{record['article_id']}.json").write_text(
                    json.dumps(record, ensure_ascii=False), encoding="utf-8"
                )

            self.assertEqual(bundle_board(board, exports), 2)
            output = exports / "Diary.jsonl"
            lines = output.read_text(encoding="utf-8").splitlines()
            self.assertEqual([json.loads(line) for line in lines], list(reversed(records)))
            self.assertEqual(bundle_board(board, exports), 2)
            self.assertEqual(output.read_text(encoding="utf-8").splitlines(), lines)
            self.assertFalse((board.parent / "Diary.jsonl").exists())

    def test_invalid_article_preserves_previous_bundle(self):
        with tempfile.TemporaryDirectory() as directory:
            board = Path(directory) / "Diary"
            board.mkdir()
            exports = Path(directory) / "exports"
            exports.mkdir()
            output = exports / "Diary.jsonl"
            output.write_text("previous output\n", encoding="utf-8")
            (board / "M.1.json").write_text(
                json.dumps({"board": "Diary", "article_id": "M.2"}), encoding="utf-8"
            )

            with self.assertRaisesRegex(ValueError, "Article ID mismatch"):
                bundle_board(board, exports)
            self.assertEqual(output.read_text(encoding="utf-8"), "previous output\n")
            self.assertFalse((exports / "Diary.jsonl.part").exists())

    def test_non_json_number_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            board = Path(directory) / "Diary"
            board.mkdir()
            exports = Path(directory) / "exports"
            (board / "M.1.json").write_text(
                '{"board":"Diary","article_id":"M.1","score":NaN}', encoding="utf-8"
            )
            with self.assertRaisesRegex(ValueError, "Invalid JSON constant"):
                bundle_board(board, exports)
            self.assertFalse((exports / "Diary.jsonl").exists())


if __name__ == "__main__":
    unittest.main()
