from pydantic import BaseModel, Field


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
