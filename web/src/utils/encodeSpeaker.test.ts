import { describe, expect, it } from "vitest";

import { encodeSpeakerIds } from "./encodeSpeaker";

describe("encodeSpeakerIds", () => {
  it("should reuse the same ids for repeated speakers", () => {
    const speakers = ["A", "B", "A"];

    const ids = encodeSpeakerIds(speakers);

    expect(ids).toEqual([0, 1, 0]);
  });

  it("should return empty ids with empty speakers", () => {
    const speakers: string[] = [];

    const ids = encodeSpeakerIds(speakers);

    expect(ids).toEqual([]);
  });

  it("should assign ids by first appearance", () => {
    const speakers = ["B", "A", "C"];

    const ids = encodeSpeakerIds(speakers);

    expect(ids).toEqual([0, 1, 2]);
  });
});
