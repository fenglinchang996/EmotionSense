import type { LongTextPredictResponse } from "../types";

export function usePredictLongText() {
  const predict = async (text: string) => {
    const response = await fetch("/api/v1/long-text/predict", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({ text }),
    });

    if (!response.ok) {
      throw new Error(`預測請求失敗：HTTP ${response.status}`);
    }

    const result: LongTextPredictResponse = await response.json();
    return result;
  };

  return { predict };
}
