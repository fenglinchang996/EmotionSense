import type { PredictResponse } from "../types";

export function usePredictShortText() {
  const endpoint = "/api/v1/short-text/predict";
  const predict = async (text: string) => {
    const response = await fetch(endpoint, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({ text }),
    });
    if (!response.ok) {
      throw new Error(`預測請求失敗：HTTP ${response.status}`);
    }

    const result: PredictResponse = await response.json();
    return result;
  };

  return { predict };
}
