export function parseDialogue(source: string) {
  const turns: { speaker: string; text: string }[] = [];
  const lines = source.split(/\r?\n/);

  for (const [index, rawLine] of lines.entries()) {
    const line = rawLine.trim();
    if (!line) continue;

    const separatorIndex = line.search(/[:：]/);

    if (separatorIndex === -1) {
      throw new Error(`第 ${index + 1} 行缺少冒號，請使用「說話者：內容」格式。`);
    }

    const speaker = line.slice(0, separatorIndex).trim();
    const text = line.slice(separatorIndex + 1).trim();

    if (!speaker || !text) {
      throw new Error(`第 ${index + 1} 行的說話者與內容都需要填寫。`);
    }

    turns.push({ speaker, text });
  }

  if (turns.length === 0) {
    throw new Error("請貼上對話內容。");
  }

  return turns;
}
