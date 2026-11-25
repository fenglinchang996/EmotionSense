import type { LongTextPredictResponse } from "../types";

export function usePredictDialogue() {
  const predict = async (texts: string[], speakers: string[]) => {
    const response = await fetch("/api/v1/dialogue/predict", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({ texts, speakers }),
    });

    if (!response.ok) {
      throw new Error(`預測請求失敗：HTTP ${response.status}`);
    }

    const result: LongTextPredictResponse = await response.json();
    return result;
  };

  return { predict };
}
