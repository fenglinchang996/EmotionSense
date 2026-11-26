import { createContext } from "react";

export type ThresholdContextValue = {
  threshold: number;
  setThreshold: (value: number) => void;
};

export const ThresholdContext = createContext<ThresholdContextValue | null>(null);
