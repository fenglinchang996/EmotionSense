import "./index.css";
import { Theme } from "@astryxdesign/core/theme";
import { StrictMode } from "react";
import { createRoot } from "react-dom/client";

import App from "./App.tsx";
import { emotionSenseTheme } from "./theme.ts";

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <Theme theme={emotionSenseTheme} mode="system">
      <App />
    </Theme>
  </StrictMode>,
);
