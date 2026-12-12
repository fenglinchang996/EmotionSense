import { useContext } from "react";

import { PredictionContext } from "../contexts/PredictionContext";

export function usePrediction() {
  const context = useContext(PredictionContext);
  if (context === null) {
    throw new Error("usePrediction must be used within a PredictionProvider");
  }
  return context;
}
