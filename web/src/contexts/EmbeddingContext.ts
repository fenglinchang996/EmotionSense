import { createContext } from "react";

import type { EmbeddingSource, EmbeddingSpec, MetaResponse, TaskName } from "../types";

export type LocalModelStatus = "idle" | "loading" | "ready" | "error";

export type DownloadProgress = {
  loaded: number;
  total: number | null;
};

export type EmbeddingContextValue = {
  isLocalSupported: boolean;
  source: EmbeddingSource;
  setSource: (source: EmbeddingSource) => void;
  meta: MetaResponse | null;
  modelStatus: LocalModelStatus;
  downloadProgress: DownloadProgress | null;
  isCached: boolean;
  error: string | null;
  loadLocalModel: () => Promise<void>;
  cancelLoadLocalModel: () => void;
  getEmbeddingSpec: (task: TaskName) => EmbeddingSpec | null;
};

export const EmbeddingContext = createContext<EmbeddingContextValue | null>(null);
