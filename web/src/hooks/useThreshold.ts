import { useContext } from "react";

import { ThresholdContext } from "../contexts/ThresholdContext";

export function useThreshold() {
  const context = useContext(ThresholdContext);
  if (context === null) {
    throw new Error("useThreshold must be used within a ThresholdProvider");
  }
  return context;
}
