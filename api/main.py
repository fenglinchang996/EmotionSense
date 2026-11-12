from contextlib import asynccontextmanager
from typing import Literal

from fastapi import FastAPI, Request
from pydantic import BaseModel, Field

from tasks.long_text.predict import Predictor as LongTextPredictor
from tasks.short_text.predict import load_model
from tasks.short_text.train import load_encoder

from .predictor import predict


@asynccontextmanager
async def lifespan(app: FastAPI):
    head, labels = load_model("go-compact")
    encoder = load_encoder()
    long_text_predictor = LongTextPredictor(encoder=encoder)

    app.state.short_text_model = (encoder, head, labels)
    app.state.long_text_predictor = long_text_predictor

    try:
        yield
    finally:
        del app.state.long_text_predictor
        del app.state.short_text_model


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


class UnitPrediction(BaseModel):
    text: str
    emotions: list[EmotionResult]


class LongTextPredictResponse(BaseModel):
    units: list[UnitPrediction]
    mode: Literal["model"]
    taxonomy: Literal["go-compact"]


@app.post("/api/v1/short-text/predict")
def predict_short_text(body: PredictRequest, request: Request) -> PredictResponse:
    encoder, head, labels = request.app.state.short_text_model
    predictions = predict(body.text, encoder, head, labels)

    return PredictResponse(
        emotions=[
            EmotionResult(id=emotion_id, score=score)
            for emotion_id, score in predictions
        ],
        mode="model",
        taxonomy="go-compact",
    )


@app.post("/api/v1/long-text/predict")
def predict_long_text(
    body: PredictRequest, request: Request
) -> LongTextPredictResponse:
    predictor = request.app.state.long_text_predictor
    results = predictor.predict(body.text)

    return LongTextPredictResponse(
        units=[
            UnitPrediction(
                text=unit["text"],
                emotions=[
                    EmotionResult(
                        id=prediction["label"],
                        score=prediction["score"],
                    )
                    for prediction in unit["predictions"]
                ],
            )
            for unit in results
        ],
        mode="model",
        taxonomy="go-compact",
    )
