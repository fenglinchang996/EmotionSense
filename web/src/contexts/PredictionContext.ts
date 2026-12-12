import { createContext } from "react";

export type PredictionContextValue = {
  isPredicting: boolean;
  runPrediction: <T>(task: () => Promise<T>) => Promise<T>;
};

export const PredictionContext = createContext<PredictionContextValue | null>(null);
