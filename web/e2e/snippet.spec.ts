import { expect, test } from "@playwright/test";

import type { ShortTextPredictResponse } from "../src/api.generated.ts";

test.beforeEach(async ({ page }) => {
  // Abort API when no fake response is assigned to avoid connect to real backend
  await page.route("**/api/**", (route) => route.abort());
});

test("should show the detected emotions for a snippet", async ({ page }) => {
  const response: ShortTextPredictResponse = {
    emotions: [
      { id: "joy", score: 0.9 },
      { id: "sadness", score: 0.1 },
    ],
  };
  await page.route("**/api/v1/snippet/predict", (route) => route.fulfill({ json: response }));

  await page.goto("/");
  await page.getByRole("textbox", { name: "待分析的短句" }).fill("今天好開心");
  await page.getByRole("button", { name: "分析", exact: true }).click();

  const result = page.getByRole("button", { name: "開心 | 愉悅" });
  await expect(result).toBeVisible();
  await expect(result).toContainText("90%");
  await expect(result).not.toContainText("難過");
});

test("should show the error message when the prediction fails", async ({ page }) => {
  await page.route("**/api/v1/snippet/predict", (route) =>
    route.fulfill({ status: 503, json: { detail: "模型尚未就緒" } }),
  );

  await page.goto("/");
  const textbox = page.getByRole("textbox", { name: "待分析的短句" });
  await textbox.fill("今天好開心");
  await page.getByRole("button", { name: "分析", exact: true }).click();

  await expect(page.getByText("分析失敗")).toBeVisible();
  await expect(page.getByText("模型尚未就緒")).toBeVisible();
  await expect(textbox).toHaveValue("今天好開心");
});
