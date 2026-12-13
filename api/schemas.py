from typing import Annotated, Self

from pydantic import (
    BaseModel,
    Field,
    StrictFloat,
    StrictInt,
    StrictStr,
    model_validator,
)

MAX_EMBEDDING_DIM = 768
MAX_UNITS = 200
MAX_TEXT_LENGTH = 500
MAX_SPEAKER_LENGTH = 100
MAX_MODEL_NAME_LENGTH = 100

VectorFloat = Annotated[StrictFloat, Field(allow_inf_nan=False)]
EmbeddingModel = Annotated[StrictStr, Field(max_length=MAX_MODEL_NAME_LENGTH)]
EmbeddingVector = Annotated[list[VectorFloat], Field(max_length=MAX_EMBEDDING_DIM)]
UnitText = Annotated[StrictStr, Field(max_length=MAX_TEXT_LENGTH)]
SpeakerName = Annotated[StrictStr, Field(max_length=MAX_SPEAKER_LENGTH)]
SpeakerId = SpeakerName | StrictInt


class SnippetPredictRequest(BaseModel):
    text: UnitText


class ArticlePredictRequest(BaseModel):
    texts: list[UnitText] = Field(strict=True, max_length=MAX_UNITS)


class DialoguePredictRequest(BaseModel):
    texts: list[UnitText] = Field(strict=True, max_length=MAX_UNITS)
    speakers: list[SpeakerName] = Field(strict=True, max_length=MAX_UNITS)

    @model_validator(mode="after")
    def validate_speakers_length(self) -> Self:
        if len(self.speakers) != len(self.texts):
            raise ValueError("speakers must match the number of texts")
        return self


class SnippetVectorPredictRequest(BaseModel):
    embedding_model: EmbeddingModel
    vector: EmbeddingVector


class ArticleVectorPredictRequest(BaseModel):
    embedding_model: EmbeddingModel
    vectors: list[EmbeddingVector] = Field(max_length=MAX_UNITS)


class DialogueVectorPredictRequest(BaseModel):
    embedding_model: EmbeddingModel
    vectors: list[EmbeddingVector] = Field(max_length=MAX_UNITS)
    speakers: list[SpeakerId] = Field(max_length=MAX_UNITS)

    @model_validator(mode="after")
    def validate_speakers_length(self) -> Self:
        if len(self.speakers) != len(self.vectors):
            raise ValueError("speakers must match the number of vectors")
        return self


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


class InputLimits(BaseModel):
    max_units: int
    max_text_length: int
    max_speaker_length: int


class MetaResponse(BaseModel):
    tasks: TasksMeta
    limits: InputLimits
