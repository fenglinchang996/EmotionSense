from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from pydantic import BaseModel, Field

from tasks.long_text.common import load_config as load_long_text_config
from tasks.long_text.predict import Predictor as LongTextPredictor
from tasks.short_text.predict import Predictor as ShortTextPredictor
from utils.embeddinggemma import load_encoder


@asynccontextmanager
async def lifespan(app: FastAPI):
    encoder = load_encoder()
    snippet_predictor = ShortTextPredictor(encoder=encoder)
    article_predictor = LongTextPredictor(
        load_long_text_config("article"), encoder=encoder
    )
    dialogue_predictor = LongTextPredictor(
        load_long_text_config("dialogue"), encoder=encoder
    )

    app.state.snippet_predictor = snippet_predictor
    app.state.article_predictor = article_predictor
    app.state.dialogue_predictor = dialogue_predictor

    try:
        yield
    finally:
        del app.state.snippet_predictor
        del app.state.article_predictor
        del app.state.dialogue_predictor


app = FastAPI(title="EmotionSense API", lifespan=lifespan)

WEB_DIST = Path(__file__).resolve().parent.parent / "web" / "dist"

app.frontend("/", directory=WEB_DIST)


class SnippetPredictRequest(BaseModel):
    text: str = Field(strict=True)


class ArticlePredictRequest(BaseModel):
    texts: list[str] = Field(strict=True)


class DialoguePredictRequest(BaseModel):
    texts: list[str] = Field(strict=True)
    speakers: list[str] = Field(strict=True)


class EmotionResult(BaseModel):
    id: str
    score: float


class PredictResponse(BaseModel):
    emotions: list[EmotionResult]


class UnitPrediction(BaseModel):
    text: str
    speaker: str | None = None
    emotions: list[EmotionResult]


class LongTextPredictResponse(BaseModel):
    units: list[UnitPrediction]


@app.post("/api/v1/snippet/predict")
def predict_snippet(body: SnippetPredictRequest, request: Request) -> PredictResponse:
    predictor = request.app.state.snippet_predictor
    results = predictor.predict_text(body.text)

    return PredictResponse(
        emotions=[
            EmotionResult(id=prediction["label"], score=prediction["score"])
            for prediction in results
        ],
    )


@app.post("/api/v1/article/predict")
def predict_article(
    body: ArticlePredictRequest, request: Request
) -> LongTextPredictResponse:
    predictor = request.app.state.article_predictor
    results = predictor.predict_texts(body.texts)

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
    )


@app.post("/api/v1/dialogue/predict")
def predict_dialogue(
    body: DialoguePredictRequest, request: Request
) -> LongTextPredictResponse:
    predictor = request.app.state.dialogue_predictor
    results = predictor.predict_texts(body.texts, speakers=body.speakers)

    return LongTextPredictResponse(
        units=[
            UnitPrediction(
                text=unit["text"],
                speaker=unit["speaker"],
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
    )
