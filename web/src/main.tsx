import "./index.css";
import { Theme } from "@astryxdesign/core/theme";
import { StrictMode } from "react";
import { createRoot } from "react-dom/client";

import App from "./App.tsx";
import { ThresholdProvider } from "./contexts/ThresholdProvider";
import { emotionsenseTheme } from "./theme/emotionsense";

import "./theme/emotionsense.css";

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <Theme theme={emotionsenseTheme} mode="system">
      <ThresholdProvider>
        <App />
      </ThresholdProvider>
    </Theme>
  </StrictMode>,
);
