import { defineConfig, devices } from "@playwright/test";

const baseURL = "http://localhost:4173";

export default defineConfig({
  testDir: "e2e",
  use: {
    ...devices["Desktop Chrome"],
    baseURL,
    contextOptions: { reducedMotion: "reduce" },
  },
  webServer: {
    command: "pnpm build && pnpm preview --port 4173 --strictPort",
    url: baseURL,
  },
});
