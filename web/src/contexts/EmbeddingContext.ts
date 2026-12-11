import type { EmbeddingEngine } from "@litert-lm/core";
import { createContext } from "react";

import type { EmbeddingSource, EmbeddingSpec, MetaResponse, TaskName } from "../types";

export type LocalModelStatus = "idle" | "loading" | "ready" | "error";

export type DownloadProgress = {
  loaded: number;
  total: number | null;
};

export type EmbeddingContextValue = {
  source: EmbeddingSource;
  setSource: (source: EmbeddingSource) => void;
  meta: MetaResponse | null;
  modelStatus: LocalModelStatus;
  downloadProgress: DownloadProgress | null;
  isCached: boolean;
  engine: EmbeddingEngine | null;
  error: string | null;
  loadLocalModel: () => Promise<void>;
  getEmbeddingSpec: (task: TaskName) => EmbeddingSpec | null;
};

export const EmbeddingContext = createContext<EmbeddingContextValue | null>(null);
