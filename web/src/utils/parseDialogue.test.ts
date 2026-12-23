import { describe, expect, it } from "vitest";

import { parseDialogue } from "./parseDialogue";

describe("parseDialogue", () => {
  it.each([
    { name: "half-width colon", source: "A:你好" },
    { name: "full-width colon", source: "A：你好" },
  ])("should parse a turn with $name", ({ source }) => {
    expect(parseDialogue(source)).toEqual([{ speaker: "A", text: "你好" }]);
  });

  it("should split only at the first colon", () => {
    const source = "A：10:30 見";

    const turns = parseDialogue(source);

    expect(turns).toEqual([{ speaker: "A", text: "10:30 見" }]);
  });

  it("should parse turns in order, skipping blank lines and trimming whitespace", () => {
    const source = "  A ： 你好  \n\n B: 嗨 ";

    const turns = parseDialogue(source);

    expect(turns).toEqual([
      { speaker: "A", text: "你好" },
      { speaker: "B", text: "嗨" },
    ]);
  });

  it.each([
    { name: "empty speaker", source: ":你好" },
    { name: "empty text", source: "A:" },
  ])("should throw error with $name", ({ source }) => {
    expect(() => parseDialogue(source)).toThrow("第 1 行的說話者與內容都需要填寫。");
  });

  it("should count blank lines when reporting the error line number", () => {
    const source = "A:Hello\n\nFine";

    expect(() => parseDialogue(source)).toThrow("第 3 行缺少冒號，請使用「說話者：內容」格式。");
  });

  it.each([
    { name: "empty source", source: "" },
    { name: "whitespace-only source", source: "  \n  " },
  ])("should throw error with $name", ({ source }) => {
    expect(() => parseDialogue(source)).toThrow("請貼上對話內容");
  });
});
