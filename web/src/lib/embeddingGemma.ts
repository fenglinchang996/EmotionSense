import type { EmbeddingSpec } from "../types";
import { LOCAL_EMBEDDING_MODEL, MODEL_CACHE_NAME, MODEL_URL } from "./embeddingConfig";
import type { DownloadProgressHandler, WorkerRequest, WorkerResponse } from "./embeddingWorker";

export { LOCAL_EMBEDDING_MODEL };
export type { DownloadProgressHandler };

type PendingRequest = {
  resolve: (response: WorkerResult) => void;
  reject: (error: Error) => void;
  onProgress?: DownloadProgressHandler;
};

type WorkerPayload =
  | { type: "load" }
  | { type: "embedText"; text: string; spec: EmbeddingSpec }
  | { type: "embedTexts"; texts: string[]; spec: EmbeddingSpec };

type WorkerResult = Exclude<WorkerResponse, { type: "progress" | "error" }>;

let worker: Worker | null = null;
let nextRequestId = 0;
const pendingRequests = new Map<number, PendingRequest>();

function handleMessage(event: MessageEvent<WorkerResponse>) {
  const response = event.data;
  const { id, type } = response;
  const pending = pendingRequests.get(id);
  if (!pending) {
    return;
  }
  if (type === "progress") {
    pending.onProgress?.(response.loaded, response.total);
    return;
  }
  pendingRequests.delete(id);
  if (type === "error") {
    pending.reject(new Error(response.message));
  } else {
    pending.resolve(response);
  }
}

function handleWorkerError(event: ErrorEvent) {
  const error = new Error(event.message || "Worker 執行發生未預期錯誤");
  pendingRequests.forEach((request) => request.reject(error));
  pendingRequests.clear();
  worker?.terminate();
  worker = null;
}

function getWorker() {
  if (worker) return worker;
  worker = new Worker(new URL("./embeddingWorker.ts", import.meta.url), { type: "module" });
  worker.addEventListener("message", handleMessage);
  worker.addEventListener("error", handleWorkerError);
  return worker;
}

function sendRequest(
  payload: WorkerPayload,
  onProgress?: DownloadProgressHandler,
): Promise<WorkerResult> {
  return new Promise((resolve, reject) => {
    const id = nextRequestId++;
    const request: PendingRequest = {
      resolve,
      reject,
      onProgress,
    };
    pendingRequests.set(id, request);
    const message: WorkerRequest = { id, ...payload };
    getWorker().postMessage(message);
  });
}

export async function isModelCached(): Promise<boolean> {
  if (typeof caches === "undefined") {
    return false;
  }
  const cache = await caches.open(MODEL_CACHE_NAME);
  const cached = await cache.match(MODEL_URL);
  return cached !== undefined;
}

export class LoadCancelledError extends Error {
  constructor() {
    super("已取消載入本機模型");
    this.name = "LoadCancelledError";
  }
}

export function cancelLoadEmbeddingGemma(): void {
  const error = new LoadCancelledError();
  pendingRequests.forEach((request) => request.reject(error));
  pendingRequests.clear();
  worker?.terminate();
  worker = null;
}

export async function loadEmbeddingGemma(options?: {
  onProgress?: DownloadProgressHandler;
}): Promise<void> {
  await sendRequest({ type: "load" }, options?.onProgress);
}

export async function embedText(text: string, spec: EmbeddingSpec): Promise<number[]> {
  const result = await sendRequest({ type: "embedText", text, spec });
  if (result.type === "embedTextResult") {
    return result.embedding;
  }
  throw new Error("未預期的 Worker 回應格式");
}

export async function embedTexts(texts: string[], spec: EmbeddingSpec): Promise<number[][]> {
  if (texts.length === 0) {
    return [];
  }
  const result = await sendRequest({ type: "embedTexts", texts, spec });
  if (result.type === "embedTextsResult") {
    return result.embeddings;
  }
  throw new Error("未預期的 Worker 回應格式");
}
