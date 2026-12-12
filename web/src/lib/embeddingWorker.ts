import { Backend, EmbeddingEngine, LiteRtLm } from "@litert-lm/core";

import type { EmbeddingSpec } from "../types";
import { MODEL_CACHE_NAME, MODEL_URL } from "./embeddingConfig";

export type DownloadProgressHandler = (loaded: number, total: number | null) => void;

export type WorkerRequest =
  | { id: number; type: "load" }
  | { id: number; type: "embedText"; text: string; spec: EmbeddingSpec }
  | { id: number; type: "embedTexts"; texts: string[]; spec: EmbeddingSpec };

export type WorkerResponse =
  | { id: number; type: "progress"; loaded: number; total: number | null }
  | { id: number; type: "loadResult" }
  | { id: number; type: "embedTextResult"; embedding: number[] }
  | { id: number; type: "embedTextsResult"; embeddings: number[][] }
  | { id: number; type: "error"; message: string };

let enginePromise: Promise<EmbeddingEngine> | undefined;

async function openModelCache(): Promise<Cache | null> {
  if (typeof caches === "undefined") {
    return null;
  }
  return caches.open(MODEL_CACHE_NAME);
}

async function getModelBlob(onProgress?: DownloadProgressHandler): Promise<Blob> {
  const cache = await openModelCache();
  const cached = await cache?.match(MODEL_URL);

  if (cached) {
    const blob = await cached.blob();
    onProgress?.(blob.size, blob.size);
    return blob;
  }

  const response = await fetch(MODEL_URL);

  if (!response.ok) {
    throw new Error(`Model download failed: ${response.status}`);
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

async function loadEngine(onProgress?: DownloadProgressHandler): Promise<EmbeddingEngine> {
  enginePromise ??= (async () => {
    try {
      const adapter = await navigator.gpu?.requestAdapter({
        powerPreference: "high-performance",
      });
      const backend = adapter ? Backend.GPU : Backend.CPU;
      const model = await getModelBlob(onProgress);
      // Workaround: @litert-lm/core@0.20.1 does not pass locateFile to the Emscripten loader,
      // so in a Web Worker (no document.currentScript) it fails to resolve the CDN .wasm URL.
      const wasmBasePath = LiteRtLm.DEFAULT_WASM_PATH.replace(/\/$/, "");
      (globalThis as Record<string, unknown>).Module = {
        locateFile: (path: string) => `${wasmBasePath}/${path}`,
      };
      return await EmbeddingEngine.create({ model, backend });
    } catch (error) {
      enginePromise = undefined;
      throw error;
    }
  })();

  return enginePromise;
}

async function embedText(text: string, spec: EmbeddingSpec): Promise<number[]> {
  if (!enginePromise) {
    throw new Error("本地模型尚未載入");
  }
  const engine = await enginePromise;
  const result = await engine.computeEmbedding(`${spec.prompt}${text}`, {
    outputSize: spec.dim,
    normalize: spec.normalize,
  });
  return result.embedding;
}

async function embedTexts(texts: string[], spec: EmbeddingSpec): Promise<number[][]> {
  if (texts.length === 0) {
    return [];
  }
  if (!enginePromise) {
    throw new Error("本地模型尚未載入");
  }
  const engine = await enginePromise;
  const inputs = texts.map((text) => `${spec.prompt}${text}`);
  const results = await engine.computeEmbeddingBatch(inputs, {
    outputSize: spec.dim,
    normalize: spec.normalize,
  });
  return results.map((result) => result.embedding);
}

function postResponse(message: WorkerResponse) {
  self.postMessage(message);
}

self.addEventListener("message", async (event: MessageEvent<WorkerRequest>) => {
  const request = event.data;
  try {
    switch (request.type) {
      case "load":
        await loadEngine((loaded, total) =>
          postResponse({ id: request.id, type: "progress", loaded, total }),
        );
        postResponse({ id: request.id, type: "loadResult" });
        break;
      case "embedText":
        const embeddedVector = await embedText(request.text, request.spec);
        postResponse({ id: request.id, type: "embedTextResult", embedding: embeddedVector });
        break;
      case "embedTexts":
        const embeddedVectors = await embedTexts(request.texts, request.spec);
        postResponse({ id: request.id, type: "embedTextsResult", embeddings: embeddedVectors });
        break;
      default:
        break;
    }
  } catch (err) {
    postResponse({
      id: request.id,
      type: "error",
      message: err instanceof Error ? err.message : "本地模型執行失敗",
    });
  }
});
