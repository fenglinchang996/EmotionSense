import "./index.css";
import { Theme } from "@astryxdesign/core/theme";
import { StrictMode } from "react";
import { createRoot } from "react-dom/client";

import App from "./App.tsx";
import { EmbeddingProvider } from "./contexts/EmbeddingProvider.tsx";
import { PredictionProvider } from "./contexts/PredictionProvider.tsx";
import { ThresholdProvider } from "./contexts/ThresholdProvider";

import "./theme/emotionsense.css";
import { emotionsenseTheme } from "./theme/emotionsense";

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <Theme theme={emotionsenseTheme} mode="light">
      <ThresholdProvider>
        <EmbeddingProvider>
          <PredictionProvider>
            <App />
          </PredictionProvider>
        </EmbeddingProvider>
      </ThresholdProvider>
    </Theme>
  </StrictMode>,
);
