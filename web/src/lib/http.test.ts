import { afterEach, describe, expect, it, vi } from "vitest";

import { requestJson } from "./http";

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("requestJson", () => {
  it("should send the request and return the parsed JSON", async () => {
    const fetchMock = vi.fn().mockResolvedValue(Response.json({ ok: true }));
    vi.stubGlobal("fetch", fetchMock);

    const result = await requestJson("/test", "請求失敗", { method: "POST" });

    expect(result).toEqual({ ok: true });
    expect(fetchMock).toHaveBeenCalledWith("/test", { method: "POST" });
  });

  it.each([
    {
      name: "a string detail",
      response: Response.json({ detail: "模型尚未載入" }, { status: 503 }),
      message: "模型尚未載入",
    },
    {
      name: "a list of validation errors",
      response: Response.json(
        { detail: [{ msg: "預測資訊不足" }, { msg: "預測結果有誤" }] },
        { status: 422 },
      ),
      message: "預測資訊不足; 預測結果有誤",
    },
    {
      name: "a non-JSON body",
      response: new Response("<html>", { status: 502 }),
      message: "HTTP 502",
    },
  ])("should throw an error for $name", async ({ response, message }) => {
    const fetchMock = vi.fn().mockResolvedValue(response);
    vi.stubGlobal("fetch", fetchMock);

    await expect(requestJson("/test", "請求失敗", { method: "POST" })).rejects.toThrow(
      `請求失敗: ${message}`,
    );
  });
});
