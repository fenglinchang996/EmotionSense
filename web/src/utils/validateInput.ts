import type { InputLimits } from "../types";

function charLength(text: string): number {
  return Array.from(text).length;
}

export function validateSnippetInput(text: string, limits: InputLimits): string | null {
  const length = charLength(text);
  if (length > limits.max_text_length) {
    return `文本長度不可超過 ${limits.max_text_length} 字元（目前為 ${length} 字元），請縮減內容後再試。`;
  }
  return null;
}

export function validateArticleInput(texts: string[], limits: InputLimits): string | null {
  if (texts.length > limits.max_units) {
    return `最多可分析 ${limits.max_units} 句（目前切分後為 ${texts.length} 句），請縮減文章長度後再試。`;
  }

  for (const [index, text] of texts.entries()) {
    const length = charLength(text);
    if (length > limits.max_text_length) {
      return `第 ${index + 1} 句長度超過上限 ${limits.max_text_length} 字元（目前為 ${length} 字元），請加入標點或換行分段後再試。`;
    }
  }

  return null;
}

export function validateDialogueInput(
  texts: string[],
  speakers: string[],
  limits: InputLimits,
): string | null {
  if (texts.length !== speakers.length) {
    return "說話者數量與對話句數不一致，請確認每則對話皆已填寫說話者與內容。";
  }

  if (texts.length > limits.max_units) {
    return `最多可分析 ${limits.max_units} 句對話（目前為 ${texts.length} 句），請刪減部分內容後再試。`;
  }

  for (const [index, text] of texts.entries()) {
    const length = charLength(text);
    if (length > limits.max_text_length) {
      return `第 ${index + 1} 句對話內容超過上限 ${limits.max_text_length} 字元（目前為 ${length} 字元），請縮減內容後再試。`;
    }
  }

  for (const [index, speaker] of speakers.entries()) {
    const length = charLength(speaker);
    if (length > limits.max_speaker_length) {
      return `第 ${index + 1} 句的說話者名稱超過上限 ${limits.max_speaker_length} 字元（目前為 ${length} 字元），請縮減名稱後再試。`;
    }
  }

  return null;
}
