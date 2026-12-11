import { useContext } from "react";

import { EmbeddingContext } from "../contexts/EmbeddingContext";

export function useEmbedding() {
  const context = useContext(EmbeddingContext);
  if (context === null) {
    throw new Error("useEmbedding must be used within a EmbeddingProvider");
  }
  return context;
}
