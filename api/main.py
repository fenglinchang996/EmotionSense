from contextlib import asynccontextmanager
from typing import Literal

from fastapi import FastAPI, Request
from pydantic import BaseModel, Field

from tasks.short_text.predict import load_model
from tasks.short_text.train import load_encoder

from .predictor import predict


@asynccontextmanager
async def lifespan(app: FastAPI):
    head, labels = load_model("go-compact")
    encoder = load_encoder()

    app.state.short_text_model = (encoder, head, labels)

    try:
        yield
    finally:
        pass


app = FastAPI(title="EmotionSense API", lifespan=lifespan)


class PredictRequest(BaseModel):
    text: str = Field(strict=True)


class EmotionResult(BaseModel):
    id: str
    score: float


class PredictResponse(BaseModel):
    emotions: list[EmotionResult]
    mode: Literal["fake", "model"]
    taxonomy: Literal["go-compact"]


@app.post("/api/v1/short-text/predict")
def predict_short_text(
    request: PredictRequest, http_request: Request
) -> PredictResponse:
    encoder, head, labels = http_request.app.state.short_text_model
    predictions = predict(request.text, encoder, head, labels)

    return PredictResponse(
        emotions=[
            EmotionResult(id=emotion_id, score=score)
            for emotion_id, score in predictions
        ],
        mode="model",
        taxonomy="go-compact",
    )
