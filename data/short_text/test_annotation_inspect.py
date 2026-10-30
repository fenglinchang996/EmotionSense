"""Validate taxonomy grouping metadata without changing annotation rules."""

from pathlib import Path
import unittest

from data.short_text.annotation_inspect import check_labels


class LabelKindValidationTest(unittest.TestCase):
    def test_all_six_kinds_are_accepted(self):
        for kind in ("emotion", "relational", "appraisal", "motivation", "cognitive", "status"):
            with self.subTest(kind=kind):
                check_labels([], [{"id": "example", "label_kind": kind}], Path("annotations.jsonl"))

    def test_missing_or_invalid_kind_is_rejected(self):
        for extra in ({}, {"label_kind": "auxiliary"}, {"label_kind": "typo"}, {"label_kind": None}, {"label_kind": []}):
            with self.subTest(extra=extra):
                with self.assertRaisesRegex(ValueError, "label_kind must be"):
                    check_labels([], [{"id": "example", **extra}], Path("annotations.jsonl"))

    def test_auxiliary_kind_is_rejected_even_with_valid_kind(self):
        with self.assertRaisesRegex(ValueError, "auxiliary_kind is not supported"):
            check_labels([], [{"id": "example", "label_kind": "appraisal", "auxiliary_kind": "stance"}], Path("annotations.jsonl"))

    def test_exclusive_labels_remain_exclusive(self):
        taxonomy = [
            {"id": "neutral", "label_kind": "status", "exclusive": True},
            {"id": "joy", "label_kind": "emotion"},
        ]
        with self.assertRaisesRegex(ValueError, "exclusive labels cannot be combined"):
            check_labels([{"labels": ["neutral", "joy"], "taxonomy_version": "fine"}], taxonomy, Path("annotations.jsonl"))


if __name__ == "__main__":
    unittest.main()
