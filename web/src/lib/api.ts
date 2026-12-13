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

async function parseErrorMessage(response: Response, fallback: string): Promise<string> {
  try {
    const data = await response.json();
    if (typeof data?.detail === "string") {
      return `${fallback}: ${data.detail}`;
    }
    if (Array.isArray(data?.detail)) {
      const messages = data.detail
        .map((item: { msg?: unknown }) => (typeof item?.msg === "string" ? item.msg : null))
        .filter((msg: string | null): msg is string => Boolean(msg));
      if (messages.length > 0) {
        return `${fallback}: ${messages.join("; ")}`;
      }
    }
  } catch {
    // ignore non-JSON error body
  }
  return `${fallback}: HTTP ${response.status}`;
}

async function postJson<TRequest, TResponse>(url: string, body: TRequest): Promise<TResponse> {
  const response = await fetch(url, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify(body),
  });

  if (!response.ok) {
    throw new Error(await parseErrorMessage(response, "預測請求失敗"));
  }

  return response.json() as Promise<TResponse>;
}

export async function fetchMeta(): Promise<MetaResponse> {
  const response = await fetch("/api/v1/meta");
  if (!response.ok) {
    throw new Error(await parseErrorMessage(response, "取得模型規格失敗"));
  }
  return response.json() as Promise<MetaResponse>;
}

export function predictSnippetText(body: SnippetPredictRequest) {
  return postJson<SnippetPredictRequest, ShortTextPredictResponse>("/api/v1/snippet/predict", body);
}

export function predictSnippetVector(body: SnippetVectorPredictRequest) {
  return postJson<SnippetVectorPredictRequest, ShortTextPredictResponse>(
    "/api/v1/snippet/predict-vector",
    body,
  );
}

export function predictArticleTexts(body: ArticlePredictRequest) {
  return postJson<ArticlePredictRequest, LongTextPredictResponse>("/api/v1/article/predict", body);
}

export function predictArticleVectors(body: ArticleVectorPredictRequest) {
  return postJson<ArticleVectorPredictRequest, LongTextPredictResponse>(
    "/api/v1/article/predict-vectors",
    body,
  );
}

export function predictDialogueTexts(body: DialoguePredictRequest) {
  return postJson<DialoguePredictRequest, LongTextPredictResponse>(
    "/api/v1/dialogue/predict",
    body,
  );
}

export function predictDialogueVectors(body: DialogueVectorPredictRequest) {
  return postJson<DialogueVectorPredictRequest, LongTextPredictResponse>(
    "/api/v1/dialogue/predict-vectors",
    body,
  );
}
