import type {
  ArticlePredictRequest,
  ArticleVectorPredictRequest,
  DialoguePredictRequest,
  DialogueVectorPredictRequest,
  LongTextPredictResponse,
  MetaResponse,
  ShortTextPredictResponse,
  SnippetPredictRequest,
  SnippetVectorPredictRequest,
} from "../types";
import { requestJson } from "./http";

function postPrediction<TRequest, TResponse>(url: string, body: TRequest): Promise<TResponse> {
  return requestJson<TResponse>(url, "預測請求失敗", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify(body),
  });
}

export function fetchMeta() {
  return requestJson<MetaResponse>("/api/v1/meta", "取得模型規格失敗");
}

export function predictSnippetText(body: SnippetPredictRequest) {
  return postPrediction<SnippetPredictRequest, ShortTextPredictResponse>(
    "/api/v1/snippet/predict",
    body,
  );
}

export function predictSnippetVector(body: SnippetVectorPredictRequest) {
  return postPrediction<SnippetVectorPredictRequest, ShortTextPredictResponse>(
    "/api/v1/snippet/predict-vector",
    body,
  );
}

export function predictArticleTexts(body: ArticlePredictRequest) {
  return postPrediction<ArticlePredictRequest, LongTextPredictResponse>(
    "/api/v1/article/predict",
    body,
  );
}

export function predictArticleVectors(body: ArticleVectorPredictRequest) {
  return postPrediction<ArticleVectorPredictRequest, LongTextPredictResponse>(
    "/api/v1/article/predict-vectors",
    body,
  );
}

export function predictDialogueTexts(body: DialoguePredictRequest) {
  return postPrediction<DialoguePredictRequest, LongTextPredictResponse>(
    "/api/v1/dialogue/predict",
    body,
  );
}

export function predictDialogueVectors(body: DialogueVectorPredictRequest) {
  return postPrediction<DialogueVectorPredictRequest, LongTextPredictResponse>(
    "/api/v1/dialogue/predict-vectors",
    body,
  );
}
