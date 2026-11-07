from typing import Literal

from fastapi import FastAPI
from pydantic import BaseModel, Field

from .predictor import predict

app = FastAPI(title="EmotionSense API")


class PredictRequest(BaseModel):
    text: str = Field(strict=True)


class EmotionResult(BaseModel):
    id: str


class PredictResponse(BaseModel):
    emotions: list[EmotionResult]
    mode: Literal["fake", "model"]


@app.post("/api/v1/short-text/predict")
def predict_short_text(request: PredictRequest) -> PredictResponse:
    emotion_ids = predict(request.text)

    return PredictResponse(
        emotions=[EmotionResult(id=emotion_id) for emotion_id in emotion_ids],
        mode="fake",
    )
