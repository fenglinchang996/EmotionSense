import unittest

from pydantic import ValidationError

from .schemas import DialoguePredictRequest


class DialoguePredictRequestTests(unittest.TestCase):
    def test_accepts_matching_speakers(self):
        request = DialoguePredictRequest(texts=["你好", "嗨"], speakers=["A", "B"])

        self.assertEqual(request.speakers, ["A", "B"])

    def test_rejects_mismatched_speakers(self):
        with self.assertRaises(ValidationError):
            DialoguePredictRequest(texts=["你好", "嗨"], speakers=["A"])
