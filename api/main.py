from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request

from tasks.long_text.common import load_config as load_long_text_config
from tasks.long_text.predict import Predictor as LongTextPredictor
from tasks.short_text.predict import Predictor as ShortTextPredictor
from utils.embeddinggemma import (
    CLASSIFICATION_PROMPT,
    MODEL_ID,
    NORMALIZE_EMBEDDINGS,
    load_encoder,
)

from .schemas import (
    ArticlePredictRequest,
    DialoguePredictRequest,
    EmbeddingSpec,
    EmotionResult,
    LongTextPredictResponse,
    MetaResponse,
    PredictResponse,
    SnippetPredictRequest,
    TaskMeta,
    UnitPrediction,
)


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


def _build_task_meta(dim: int) -> TaskMeta:
    return TaskMeta(
        embedding=EmbeddingSpec(
            model=MODEL_ID,
            dim=dim,
            prompt=CLASSIFICATION_PROMPT,
            normalize=NORMALIZE_EMBEDDINGS,
        )
    )


@app.get("/api/v1/meta")
def get_meta(request: Request) -> MetaResponse:
    return MetaResponse(
        tasks={
            "snippet": _build_task_meta(request.app.state.snippet_predictor.dim),
            "article": _build_task_meta(request.app.state.article_predictor.dim),
            "dialogue": _build_task_meta(request.app.state.dialogue_predictor.dim),
        }
    )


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
