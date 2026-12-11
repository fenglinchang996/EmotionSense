import type { EmbeddingEngine } from "@litert-lm/core";
import { useCallback, useEffect, useState, type ReactNode } from "react";

import { fetchMeta } from "../lib/api";
import { LOCAL_EMBEDDING_MODEL, isModelCached, loadEmbeddingGemma } from "../lib/embeddingGemma";
import type { EmbeddingSource, EmbeddingSpec, MetaResponse, TaskName } from "../types";
import { EmbeddingContext, type DownloadProgress, type LocalModelStatus } from "./EmbeddingContext";

export function EmbeddingProvider({ children }: { children: ReactNode }) {
  const [source, setSource] = useState<EmbeddingSource>("server");
  const [meta, setMeta] = useState<MetaResponse | null>(null);
  const [modelStatus, setModelStatus] = useState<LocalModelStatus>("idle");
  const [downloadProgress, setDownloadProgress] = useState<DownloadProgress | null>(null);
  const [isCached, setIsCached] = useState(false);
  const [engine, setEngine] = useState<EmbeddingEngine | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;

    void fetchMeta()
      .then((result) => {
        if (!cancelled) setMeta(result);
      })
      .catch((err) => {
        console.error("取得模型規格失敗：", err);
      });

    void isModelCached()
      .then((cached) => {
        if (!cancelled) setIsCached(cached);
      })
      .catch(() => {
        // ignore cache check failure
      });

    return () => {
      cancelled = true;
    };
  }, []);

  const loadLocalModel = useCallback(async () => {
    if (modelStatus === "loading" || modelStatus === "ready") return;
    setModelStatus("loading");
    setError(null);

    try {
      const [loadedEngine, loadedMeta] = await Promise.all([
        loadEmbeddingGemma({
          onProgress: (loaded, total) => setDownloadProgress({ loaded, total }),
        }),
        meta ? Promise.resolve(meta) : fetchMeta(),
      ]);

      setEngine(loadedEngine);
      setMeta(loadedMeta);
      setIsCached(true);
      setModelStatus("ready");
    } catch (err) {
      setError(err instanceof Error ? err.message : "載入本地模型失敗");
      setModelStatus("error");
    }
  }, [meta, modelStatus]);

  const getEmbeddingSpec = useCallback(
    (task: TaskName): EmbeddingSpec | null => {
      const spec = meta?.tasks[task].embedding;
      if (!spec || spec.model !== LOCAL_EMBEDDING_MODEL) {
        return null;
      }
      return spec;
    },
    [meta],
  );

  return (
    <EmbeddingContext
      value={{
        source,
        setSource,
        meta,
        modelStatus,
        downloadProgress,
        isCached,
        engine,
        error,
        loadLocalModel,
        getEmbeddingSpec,
      }}
    >
      {children}
    </EmbeddingContext>
  );
}
