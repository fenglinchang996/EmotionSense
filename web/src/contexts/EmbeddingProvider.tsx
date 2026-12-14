import { useCallback, useEffect, useState, type ReactNode } from "react";

import { fetchMeta } from "../lib/api";
import {
  LOCAL_EMBEDDING_MODEL,
  LoadCancelledError,
  cancelLoadEmbeddingGemma,
  isLocalEmbeddingSupported,
  isModelCached,
  loadEmbeddingGemma,
} from "../lib/embeddingGemma";
import type { EmbeddingSource, EmbeddingSpec, MetaResponse, TaskName } from "../types";
import { EmbeddingContext, type DownloadProgress, type LocalModelStatus } from "./EmbeddingContext";

export function EmbeddingProvider({ children }: { children: ReactNode }) {
  const [isLocalSupported, setIsLocalSupported] = useState(false);
  const [source, setSource] = useState<EmbeddingSource>("server");
  const [meta, setMeta] = useState<MetaResponse | null>(null);
  const [modelStatus, setModelStatus] = useState<LocalModelStatus>("idle");
  const [downloadProgress, setDownloadProgress] = useState<DownloadProgress | null>(null);
  const [isCached, setIsCached] = useState(false);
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

    void isLocalEmbeddingSupported().then(async (supported) => {
      if (cancelled || !supported) return;
      const cached = await isModelCached().catch(() => false);
      if (cancelled) return;
      setIsCached(cached);
      setIsLocalSupported(true);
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
      const [, loadedMeta] = await Promise.all([
        loadEmbeddingGemma({
          onProgress: (loaded, total) => setDownloadProgress({ loaded, total }),
        }),
        meta ? Promise.resolve(meta) : fetchMeta(),
      ]);

      setMeta(loadedMeta);
      setIsCached(true);

      const hasIncompatibleModel = Object.values(loadedMeta.tasks).some(
        (taskMeta) => taskMeta.embedding.model !== LOCAL_EMBEDDING_MODEL,
      );
      if (hasIncompatibleModel) {
        throw new Error("目前瀏覽器端模型與伺服器規格不相容，請改用伺服器或重新整理頁面。");
      }

      setModelStatus("ready");
    } catch (err) {
      if (err instanceof LoadCancelledError) {
        return;
      }
      setError(err instanceof Error ? err.message : "載入本地模型失敗");
      setModelStatus("error");
    }
  }, [meta, modelStatus]);

  const cancelLoadLocalModel = useCallback(() => {
    cancelLoadEmbeddingGemma();
    setModelStatus("idle");
    setDownloadProgress(null);
    setError(null);
    setSource("server");
  }, []);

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
        isLocalSupported,
        source,
        setSource,
        meta,
        modelStatus,
        downloadProgress,
        isCached,
        error,
        loadLocalModel,
        cancelLoadLocalModel,
        getEmbeddingSpec,
      }}
    >
      {children}
    </EmbeddingContext>
  );
}
