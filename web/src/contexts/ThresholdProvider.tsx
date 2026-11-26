import { useState, type ReactNode } from "react";

import { DEFAULT_EMOTION_THRESHOLD } from "../constants";
import { ThresholdContext } from "./ThresholdContext";

export function ThresholdProvider({ children }: { children: ReactNode }) {
  const [threshold, setThreshold] = useState(DEFAULT_EMOTION_THRESHOLD);

  return <ThresholdContext value={{ threshold, setThreshold }}>{children}</ThresholdContext>;
}
