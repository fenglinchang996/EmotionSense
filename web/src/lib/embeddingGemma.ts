import { Backend, EmbeddingEngine } from "@litert-lm/core";

import type { EmbeddingSpec } from "../types";

export const LOCAL_EMBEDDING_MODEL = "google/embeddinggemma-2";

const MODEL_CACHE_NAME = "embeddinggemma-model";
const MODEL_URL =
  "https://huggingface.co/litert-community/embeddinggemma-2-text-270m-litert-lm/resolve/main/embeddinggemma-2-text-270m.litertlm";

export type DownloadProgressHandler = (loaded: number, total: number | null) => void;

let enginePromise: Promise<EmbeddingEngine> | undefined;

async function openModelCache(): Promise<Cache | null> {
  if (typeof caches === "undefined") {
    return null;
  }
  return caches.open(MODEL_CACHE_NAME);
}

export async function isModelCached(): Promise<boolean> {
  const cache = await openModelCache();
  if (!cache) return false;

  const cached = await cache.match(MODEL_URL);
  return cached !== undefined;
}

export async function getModelBlob(onProgress?: DownloadProgressHandler): Promise<Blob> {
  const cache = await openModelCache();
  const cached = await cache?.match(MODEL_URL);

  if (cached) {
    const blob = await cached.blob();
    onProgress?.(blob.size, blob.size);
    return blob;
  }

  const response = await fetch(MODEL_URL);

  if (!response.ok) {
    throw new Error(`Model downloaded failed: ${response.status}`);
  }

  if (!onProgress || !response.body) {
    await cache?.put(MODEL_URL, response.clone());
    return response.blob();
  }

  const contentLength = response.headers.get("content-length");
  const total = contentLength ? Number(contentLength) : null;
  const reader = response.body.getReader();
  const chunks: Uint8Array<ArrayBuffer>[] = [];
  let loaded = 0;

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;

    chunks.push(value);
    loaded += value.byteLength;
    onProgress(loaded, total);
  }

  const blob = new Blob(chunks);
  await cache?.put(MODEL_URL, new Response(blob));
  return blob;
}

export async function loadEmbeddingGemma(options?: {
  onProgress?: DownloadProgressHandler;
}): Promise<EmbeddingEngine> {
  enginePromise ??= (async () => {
    try {
      const adapter = await navigator.gpu?.requestAdapter({
        powerPreference: "high-performance",
      });
      const backend = adapter ? Backend.GPU : Backend.CPU;
      const model = await getModelBlob(options?.onProgress);
      const engine = await EmbeddingEngine.create({ model, backend });
      return engine;
    } catch (error) {
      enginePromise = undefined;
      throw error;
    }
  })();

  return enginePromise;
}

export async function embedText(
  engine: EmbeddingEngine,
  text: string,
  spec: EmbeddingSpec,
): Promise<number[]> {
  const result = await engine.computeEmbedding(`${spec.prompt}${text}`, {
    outputSize: spec.dim,
    normalize: spec.normalize,
  });

  return result.embedding;
}

export async function embedTexts(
  engine: EmbeddingEngine,
  texts: string[],
  spec: EmbeddingSpec,
): Promise<number[][]> {
  if (texts.length === 0) {
    return [];
  }

  const inputs = texts.map((text) => `${spec.prompt}${text}`);

  const results = await engine.computeEmbeddingBatch(inputs, {
    outputSize: spec.dim,
    normalize: spec.normalize,
  });

  return results.map((result) => result.embedding);
}
