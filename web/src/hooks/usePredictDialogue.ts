import { predictDialogueTexts, predictDialogueVectors } from "../lib/api";
import { embedTexts } from "../lib/embeddingGemma";
import { encodeSpeakerIds } from "../utils/encodeSpeaker";
import { useEmbedding } from "./useEmbedding";
import { usePrediction } from "./usePrediction";

export function usePredictDialogue() {
  const { source, meta, modelStatus, getEmbeddingSpec } = useEmbedding();
  const { isPredicting, runPrediction } = usePrediction();
  const spec = getEmbeddingSpec("dialogue");
  const canPredict = source === "server" || (modelStatus === "ready" && spec !== null);

  const predict = (texts: string[], speakers: string[]) =>
    runPrediction(async () => {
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
        return predictDialogueVectors({
          embedding_model: spec.model,
          vectors,
          speakers: encodeSpeakerIds(speakers),
        });
      }

      return predictDialogueTexts({ texts, speakers });
    });

  return { predict, canPredict, isPredicting };
}
