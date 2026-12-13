from collections.abc import Sequence
from contextlib import asynccontextmanager
from pathlib import Path

import torch
from fastapi import FastAPI, HTTPException, Request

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
    MAX_SPEAKER_LENGTH,
    MAX_TEXT_LENGTH,
    MAX_UNITS,
    ArticlePredictRequest,
    ArticleVectorPredictRequest,
    DialoguePredictRequest,
    DialogueVectorPredictRequest,
    EmbeddingSpec,
    EmotionResult,
    InputLimits,
    LongTextPredictResponse,
    MetaResponse,
    Prediction,
    ShortTextPredictResponse,
    SnippetPredictRequest,
    SnippetVectorPredictRequest,
    TaskMeta,
    TasksMeta,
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


def _validate_embedding_model(embedding_model: str) -> None:
    if embedding_model != MODEL_ID:
        raise HTTPException(
            status_code=422,
            detail=(
                f"Unsupported embedding_model: {embedding_model!r}, "
                f"expected {MODEL_ID!r}"
            ),
        )


def _to_vectors_tensor(vectors: Sequence[Sequence[float]], dim: int) -> torch.Tensor:
    if not vectors:
        return torch.empty((0, dim), dtype=torch.float32)
    return torch.tensor(vectors, dtype=torch.float32)


def _to_short_text_predict_response(result: list[dict]) -> ShortTextPredictResponse:
    return ShortTextPredictResponse(
        emotions=[
            EmotionResult(id=prediction["label"], score=prediction["score"])
            for prediction in result
        ]
    )


def _to_long_text_response(results: list[list[dict]]) -> LongTextPredictResponse:
    return LongTextPredictResponse(
        units=[
            Prediction(
                emotions=[
                    EmotionResult(id=prediction["label"], score=prediction["score"])
                    for prediction in unit_predictions
                ],
            )
            for unit_predictions in results
        ],
    )


@app.get("/api/v1/meta")
def get_meta(request: Request) -> MetaResponse:
    return MetaResponse(
        tasks=TasksMeta(
            snippet=_build_task_meta(request.app.state.snippet_predictor.dim),
            article=_build_task_meta(request.app.state.article_predictor.dim),
            dialogue=_build_task_meta(request.app.state.dialogue_predictor.dim),
        ),
        limits=InputLimits(
            max_units=MAX_UNITS,
            max_text_length=MAX_TEXT_LENGTH,
            max_speaker_length=MAX_SPEAKER_LENGTH,
        ),
    )


@app.post("/api/v1/snippet/predict")
def predict_snippet(
    body: SnippetPredictRequest, request: Request
) -> ShortTextPredictResponse:
    predictor = request.app.state.snippet_predictor
    result = predictor.predict_text(body.text)

    return _to_short_text_predict_response(result)


@app.post("/api/v1/snippet/predict-vector")
def predict_snippet_vector(
    body: SnippetVectorPredictRequest, request: Request
) -> ShortTextPredictResponse:
    _validate_embedding_model(body.embedding_model)
    predictor = request.app.state.snippet_predictor

    try:
        vector = torch.tensor(body.vector, dtype=torch.float32)
        result = predictor.predict_vector(vector)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    return _to_short_text_predict_response(result)


@app.post("/api/v1/article/predict")
def predict_article(
    body: ArticlePredictRequest, request: Request
) -> LongTextPredictResponse:
    predictor = request.app.state.article_predictor
    results = predictor.predict_texts(body.texts)

    return _to_long_text_response(results)


@app.post("/api/v1/article/predict-vectors")
def predict_article_vectors(
    body: ArticleVectorPredictRequest, request: Request
) -> LongTextPredictResponse:
    _validate_embedding_model(body.embedding_model)
    predictor = request.app.state.article_predictor

    try:
        vectors = _to_vectors_tensor(body.vectors, predictor.dim)
        results = predictor.predict_vectors(vectors)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    return _to_long_text_response(results)


@app.post("/api/v1/dialogue/predict")
def predict_dialogue(
    body: DialoguePredictRequest, request: Request
) -> LongTextPredictResponse:
    predictor = request.app.state.dialogue_predictor

    try:
        results = predictor.predict_texts(body.texts, speakers=body.speakers)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    return _to_long_text_response(results)


@app.post("/api/v1/dialogue/predict-vectors")
def predict_dialogue_vectors(
    body: DialogueVectorPredictRequest, request: Request
) -> LongTextPredictResponse:
    _validate_embedding_model(body.embedding_model)
    predictor = request.app.state.dialogue_predictor

    try:
        vectors = _to_vectors_tensor(body.vectors, predictor.dim)
        results = predictor.predict_vectors(vectors, speakers=body.speakers)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    return _to_long_text_response(results)
