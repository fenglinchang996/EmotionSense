import type { EmotionResult, TasksMeta } from "./api.generated";

export type {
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
} from "./api.generated";

export type Emotion = {
  id: string;
  zh: string;
  en: string;
  definition: string;
  display: string[];
  emoji: string;
};

export type TaskName = keyof TasksMeta;

export type EmbeddingSource = "local" | "server";

export type EmotionPrediction = EmotionResult;
