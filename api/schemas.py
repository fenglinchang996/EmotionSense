from typing import Annotated

from pydantic import BaseModel, Field, StrictFloat, StrictInt, StrictStr

MAX_UNITS = 500

VectorFloat = Annotated[StrictFloat, Field(allow_inf_nan=False)]
SpeakerId = StrictStr | StrictInt


class SnippetPredictRequest(BaseModel):
    text: str = Field(strict=True)


class ArticlePredictRequest(BaseModel):
    texts: list[str] = Field(strict=True)


class DialoguePredictRequest(BaseModel):
    texts: list[str] = Field(strict=True)
    speakers: list[str] = Field(strict=True)


class SnippetVectorPredictRequest(BaseModel):
    embedding_model: StrictStr
    vector: list[VectorFloat]


class ArticleVectorPredictRequest(BaseModel):
    embedding_model: StrictStr
    vectors: list[list[VectorFloat]] = Field(max_length=MAX_UNITS)


class DialogueVectorPredictRequest(BaseModel):
    embedding_model: StrictStr
    vectors: list[list[VectorFloat]] = Field(max_length=MAX_UNITS)
    speakers: list[SpeakerId] = Field(max_length=MAX_UNITS)


class EmotionResult(BaseModel):
    id: str
    score: float


class Prediction(BaseModel):
    emotions: list[EmotionResult]


class ShortTextPredictResponse(Prediction):
    pass


class LongTextPredictResponse(BaseModel):
    units: list[Prediction]


class EmbeddingSpec(BaseModel):
    model: str
    dim: int
    prompt: str
    normalize: bool


class TaskMeta(BaseModel):
    embedding: EmbeddingSpec


class TasksMeta(BaseModel):
    snippet: TaskMeta
    article: TaskMeta
    dialogue: TaskMeta


class MetaResponse(BaseModel):
    tasks: TasksMeta
