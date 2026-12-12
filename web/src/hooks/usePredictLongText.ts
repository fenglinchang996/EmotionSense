import { predictArticleTexts, predictArticleVectors } from "../lib/api";
import { embedTexts } from "../lib/embeddingGemma";
import { useEmbedding } from "./useEmbedding";

export function usePredictLongText() {
  const { source, meta, modelStatus, getEmbeddingSpec } = useEmbedding();
  const spec = getEmbeddingSpec("article");
  const canPredict = source === "server" || (modelStatus === "ready" && spec !== null);

  const predict = async (texts: string[]) => {
    if (source === "local") {
      if (modelStatus !== "ready") {
        throw new Error("本地模型尚未就緒");
      }
      if (!meta) {
        throw new Error("無法取得後端模型規格");
      }
      if (!spec) {
        throw new Error("目前本地模型與後端規格不相容");
      }
      const vectors = await embedTexts(texts, spec);
      return predictArticleVectors({ embedding_model: spec.model, vectors });
    }

    return predictArticleTexts({ texts });
  };

  return { predict, canPredict };
}
