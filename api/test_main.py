import unittest

from fastapi.testclient import TestClient

from .main import app
from .schemas import MAX_UNITS

PREDICT_RESULT = [
    [{"label": "joy", "score": 0.9}],
    [{"label": "neutral", "score": 0.8}],
]


class FakePredictor:
    def predict_texts(self, texts, speakers=None):
        self.received_speakers = speakers
        return PREDICT_RESULT


client = TestClient(app)


class DialoguePredictApiTests(unittest.TestCase):
    def setUp(self):
        self.fake = FakePredictor()
        app.state.dialogue_predictor = self.fake

    def test_rejects_mismatched_speakers(self):
        response = client.post(
            "/api/v1/dialogue/predict",
            json={"texts": ["你好", "嗨"], "speakers": ["A"]},
        )

        self.assertEqual(response.status_code, 422)

    def test_returns_emotions_for_each_text(self):
        response = client.post(
            "/api/v1/dialogue/predict",
            json={"texts": ["你好", "嗨"], "speakers": ["A", "B"]},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(),
            {
                "units": [
                    {"emotions": [{"id": "joy", "score": 0.9}]},
                    {"emotions": [{"id": "neutral", "score": 0.8}]},
                ]
            },
        )

    def test_passes_speakers_to_predictor(self):
        client.post(
            "/api/v1/dialogue/predict",
            json={"texts": ["你好", "嗨"], "speakers": ["A", "B"]},
        )
        self.assertEqual(self.fake.received_speakers, ["A", "B"])


class ArticlePredictApiTests(unittest.TestCase):
    def setUp(self):
        self.fake = FakePredictor()
        app.state.article_predictor = self.fake

    def test_returns_emotions_for_each_text(self):
        response = client.post(
            "/api/v1/article/predict", json={"texts": ["你好", "嗨"]}
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(),
            {
                "units": [
                    {"emotions": [{"id": "joy", "score": 0.9}]},
                    {"emotions": [{"id": "neutral", "score": 0.8}]},
                ]
            },
        )

    def test_rejects_too_many_texts(self):
        response = client.post(
            "/api/v1/article/predict", json={"texts": ["你好"] * (MAX_UNITS + 1)}
        )

        self.assertEqual(response.status_code, 422)

    def test_accepts_max_texts(self):
        response = client.post(
            "/api/v1/article/predict", json={"texts": ["你好"] * MAX_UNITS}
        )

        self.assertEqual(response.status_code, 200)
