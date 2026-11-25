const sentenceSegmenter = new Intl.Segmenter("zh-Hant", {
  granularity: "sentence",
});

export function splitArticleIntoSentence(text: string): string[] {
  return Array.from(sentenceSegmenter.segment(text), (part) => part.segment.trim()).filter(
    (sentence) => sentence.length > 0,
  );
}
