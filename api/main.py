from contextlib import asynccontextmanager
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, Request
from pydantic import BaseModel, Field

from tasks.long_text.common import load_config as load_long_text_config
from tasks.long_text.predict import Predictor as LongTextPredictor
from tasks.short_text.predict import Predictor as ShortTextPredictor
from utils.embeddinggemma import load_encoder


@asynccontextmanager
async def lifespan(app: FastAPI):
    encoder = load_encoder()
    short_text_predictor = ShortTextPredictor(encoder=encoder)
    long_text_predictor = LongTextPredictor(
        load_long_text_config("dialogue"), encoder=encoder
    )

    app.state.short_text_predictor = short_text_predictor
    app.state.long_text_predictor = long_text_predictor

    try:
        yield
    finally:
        del app.state.short_text_predictor
        del app.state.long_text_predictor


app = FastAPI(title="EmotionSense API", lifespan=lifespan)

WEB_DIST = Path(__file__).resolve().parent.parent / "web" / "dist"

app.frontend("/", directory=WEB_DIST)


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
    predictor = request.app.state.short_text_predictor
    print("init predictor")
    results = predictor.predict(body.text)

    return PredictResponse(
        emotions=[
            EmotionResult(id=prediction["label"], score=prediction["score"])
            for prediction in results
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
