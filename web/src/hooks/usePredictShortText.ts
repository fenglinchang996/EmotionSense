import { predictSnippetText, predictSnippetVector } from "../lib/api";
import { embedText } from "../lib/embeddingGemma";
import { validateSnippetInput } from "../utils/validateInput";
import { useEmbedding } from "./useEmbedding";
import { usePrediction } from "./usePrediction";

export function usePredictShortText() {
  const { source, meta, modelStatus, getEmbeddingSpec } = useEmbedding();
  const { isPredicting, runPrediction } = usePrediction();
  const spec = getEmbeddingSpec("snippet");
  const canPredict = source === "server" || (modelStatus === "ready" && spec !== null);

  const predict = (text: string) =>
    runPrediction(async () => {
      if (meta) {
        const validationError = validateSnippetInput(text, meta.limits);
        if (validationError) {
          throw new Error(validationError);
        }
      }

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
        const vector = await embedText(text.trim(), spec);
        return predictSnippetVector({ embedding_model: spec.model, vector });
      }

      return predictSnippetText({ text });
    });

  return { predict, canPredict, isPredicting };
}
