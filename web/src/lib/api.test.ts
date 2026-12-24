import { afterEach, describe, expect, it, vi } from "vitest";

import type { ShortTextPredictResponse } from "../types";
import {
  fetchMeta,
  predictArticleTexts,
  predictArticleVectors,
  predictDialogueTexts,
  predictDialogueVectors,
  predictSnippetText,
  predictSnippetVector,
} from "./api";
import { requestJson } from "./http";

vi.mock("./http", () => ({ requestJson: vi.fn() }));

afterEach(() => {
  vi.resetAllMocks();
});

describe("api", () => {
  it("should post the snippet text and return the response", async () => {
    const response: ShortTextPredictResponse = { emotions: [{ id: "joy", score: 0.9 }] };
    vi.mocked(requestJson).mockResolvedValue(response);

    const result = await predictSnippetText({ text: "今天好開心" });

    expect(result).toEqual(response);
    expect(requestJson).toHaveBeenCalledWith(
      "/api/v1/snippet/predict",
      "預測請求失敗",
      expect.objectContaining({
        method: "POST",
        body: JSON.stringify({ text: "今天好開心" }),
      }),
    );
  });

  it.each([
    {
      url: "/api/v1/snippet/predict",
      call: () => predictSnippetText({ text: "text" }),
    },
    {
      url: "/api/v1/snippet/predict-vector",
      call: () => predictSnippetVector({ embedding_model: "model", vector: [0] }),
    },
    {
      url: "/api/v1/article/predict",
      call: () => predictArticleTexts({ texts: ["text"] }),
    },
    {
      url: "/api/v1/article/predict-vectors",
      call: () => predictArticleVectors({ embedding_model: "model", vectors: [[0]] }),
    },
    {
      url: "/api/v1/dialogue/predict",
      call: () => predictDialogueTexts({ texts: ["text"], speakers: ["A"] }),
    },
    {
      url: "/api/v1/dialogue/predict-vectors",
      call: () =>
        predictDialogueVectors({ embedding_model: "model", vectors: [[0]], speakers: [0] }),
    },
  ])("should post to $url", async ({ url, call }) => {
    await call();

    expect(requestJson).toHaveBeenCalledWith(url, "預測請求失敗", expect.anything());
  });

  it("should fetch the model metadata", async () => {
    await fetchMeta();

    expect(requestJson).toHaveBeenCalledWith("/api/v1/meta", "取得模型規格失敗");
  });
});
