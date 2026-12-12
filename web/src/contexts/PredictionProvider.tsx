import { useCallback, useState, type ReactNode } from "react";

import { PredictionContext } from "./PredictionContext";

export function PredictionProvider({ children }: { children: ReactNode }) {
  const [pendingCount, setPendingCount] = useState(0);

  const runPrediction = useCallback(async <T,>(task: () => Promise<T>): Promise<T> => {
    setPendingCount((count) => count + 1);
    try {
      return await task();
    } finally {
      setPendingCount((count) => count - 1);
    }
  }, []);

  return (
    <PredictionContext value={{ isPredicting: pendingCount > 0, runPrediction }}>
      {children}
    </PredictionContext>
  );
}
