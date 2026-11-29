import { Backend, EmbeddingEngine } from "@litert-lm/core";

const MODEL_URL =
  "https://huggingface.co/litert-community/embeddinggemma-2-text-270m-litert-lm/resolve/main/embeddinggemma-2-text-270m.litertlm";

let enginePromise: Promise<EmbeddingEngine> | undefined;

export async function getModelBlob(): Promise<Blob> {
  const cache = await caches.open("embeddinggemma-model");
  const cached = await cache.match(MODEL_URL);

  if (cached) {
    return cached.blob();
  }

  const response = await fetch(MODEL_URL);

  if (!response.ok) {
    throw new Error(`Model downloaded failed: ${response.status}`);
  }

  await cache.put(MODEL_URL, response.clone());
  return response.blob();
}

export async function loadEmbeddingGemma() {
  enginePromise ??= (async () => {
    try {
      const adapter = await navigator.gpu?.requestAdapter({
        powerPreference: "high-performance",
      });
      const backend = adapter ? Backend.GPU : Backend.CPU;
      const model = await getModelBlob();
      const engine = await EmbeddingEngine.create({ model, backend });
      return engine;
    } catch (error) {
      enginePromise = undefined;
      throw error;
    }
  })();

  return enginePromise;
}

export async function embedText(engine: EmbeddingEngine, text: string): Promise<number[]> {
  const result = await engine.computeEmbedding(`task: classification | query: ${text}`, {
    outputSize: 768,
    normalize: true,
  });

  return result.embedding;
}

export async function embedTexts(engine: EmbeddingEngine, texts: string[]): Promise<number[][]> {
  const inputs = texts.map((text) => `task: classification | query: ${text}`);

  const results = await engine.computeEmbeddingBatch(inputs, {
    outputSize: 768,
    normalize: true,
  });

  return results.map((result) => result.embedding);
}
