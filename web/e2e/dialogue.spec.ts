import { expect, test } from "@playwright/test";

import type { LongTextPredictResponse } from "../src/api.generated.ts";

test.beforeEach(async ({ page }) => {
  // Abort API when no fake response is assigned to avoid connect to real backend
  await page.route("**/api/**", (route) => route.abort());
});

test("should analyze a pasted dialogue", async ({ page }) => {
  const response: LongTextPredictResponse = {
    units: [
      { emotions: [{ id: "curiosity", score: 0.8 }] },
      { emotions: [{ id: "joy", score: 0.7 }] },
    ],
  };
  await page.route("**/api/v1/dialogue/predict", (route) => route.fulfill({ json: response }));

  await page.goto("/");
  await page.getByRole("radiogroup").getByRole("radio", { name: "對話" }).click();
  await page.getByRole("button", { name: "貼上對話" }).click();
  const dialog = page.getByRole("dialog", { name: "貼上對話" });
  await dialog
    .getByRole("textbox", { name: "對話內容" })
    .fill("John: What's that?\nLisa: It's a cool thing!");
  await dialog.getByRole("button", { name: "匯入" }).click();
  await page.getByRole("button", { name: "分析", exact: true }).click();

  await expect(page.getByRole("button", { name: "John" })).toContainText("好奇");
  await expect(page.getByRole("button", { name: "Lisa" })).toContainText("開心 | 愉悅");
});
