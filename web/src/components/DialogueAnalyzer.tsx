import { Button } from "@astryxdesign/core/Button";
import { Divider } from "@astryxdesign/core/Divider";
import { EmptyState } from "@astryxdesign/core/EmptyState";
import { Heading } from "@astryxdesign/core/Heading";
import { Text } from "@astryxdesign/core/Text";
import { TextInput } from "@astryxdesign/core/TextInput";
import { VStack } from "@astryxdesign/core/VStack";
import { nanoid } from "nanoid";
import { useState } from "react";

import { useEmbedding } from "../hooks/useEmbedding";
import { usePredictDialogue } from "../hooks/usePredictDialogue";
import { useThreshold } from "../hooks/useThreshold";
import type { EmbeddingSource, EmotionPrediction } from "../types";
import { PasteDialogueDialog } from "./PasteDialogueDialog";
import { ResultCard } from "./ResultCard";

type DialogueTurn = {
  id: string;
  speaker: string;
  text: string;
};

type DialogueResult = {
  speaker: string;
  text: string;
  emotions: EmotionPrediction[];
};

export function DialogueAnalyzer() {
  const { threshold } = useThreshold();
  const { source } = useEmbedding();
  const [dialogue, setDialogue] = useState<DialogueTurn[]>(() => [
    { id: nanoid(), speaker: "", text: "" },
  ]);

  const addTurn = () => {
    setDialogue((prevDialogue) => [...prevDialogue, { id: nanoid(), speaker: "", text: "" }]);
    setResults(null);
    setError(null);
  };

  const removeTurn = (id: string) => {
    setDialogue((prevDialogue) => prevDialogue.filter((turn) => turn.id !== id));
    setResults(null);
    setError(null);
  };

  const updateTurn = (id: string, newSpeaker: string, newText: string) => {
    setDialogue((prevDialogue) =>
      prevDialogue.map((turn) =>
        turn.id === id ? { ...turn, speaker: newSpeaker, text: newText } : turn,
      ),
    );
    setResults(null);
    setError(null);
  };

  const [results, setResults] = useState<DialogueResult[] | null>(null);
  const [error, setError] = useState<{ message: string; source: EmbeddingSource } | null>(null);
  const { predict, canPredict, isPredicting } = usePredictDialogue();
  const errorMessage = error?.source === source ? error.message : null;

  const validTurns = dialogue.filter(
    (turn) => turn.speaker.trim() !== "" && turn.text.trim() !== "",
  );

  const hasIncompleteTurn = dialogue.some((turn) => {
    const isSpeakerEmpty = turn.speaker.trim() === "";
    const isTextEmpty = turn.text.trim() === "";
    return isSpeakerEmpty !== isTextEmpty;
  });

  const canAnalyze = validTurns.length > 0 && !hasIncompleteTurn && canPredict;

  async function handleAnalyze() {
    if (!canAnalyze || isPredicting) return;
    setResults(null);
    setError(null);
    try {
      const texts = validTurns.map((turn) => turn.text.trim());
      const speakers = validTurns.map((turn) => turn.speaker.trim());
      const response = await predict(texts, speakers);
      setResults(
        texts.map((turnText, index) => ({
          speaker: speakers[index],
          text: turnText,
          emotions: response.units[index].emotions,
        })),
      );
    } catch (err) {
      console.error("分析失敗：", err);
      setError({ message: err instanceof Error ? err.message : "分析失敗", source });
    }
  }

  const [isPasteOpen, setIsPasteOpen] = useState(false);

  const handleImportTurns = (turns: { speaker: string; text: string }[]) => {
    setDialogue(turns.map((turn) => ({ id: nanoid(), ...turn })));
    setResults(null);
    setError(null);
  };

  return (
    <>
      <VStack gap={3}>
        <Text as="p" type="supporting" size="base">
          依序填寫說話者與內容，同一位說話者請使用相同名稱。
        </Text>
        <div className="flex flex-col gap-[12px] sm:gap-[8px]">
          {dialogue.map((turn, index) => (
            <div
              key={turn.id}
              className="grid grid-cols-[minmax(0,1fr)_auto] items-center gap-[8px] sm:grid-cols-[140px_minmax(0,1fr)_auto]"
            >
              <TextInput
                label={`第 ${index + 1} 則說話者`}
                isLabelHidden
                value={turn.speaker}
                placeholder="說話者"
                width="100%"
                onChange={(newVal) => updateTurn(turn.id, newVal, turn.text)}
              />
              <div className="col-span-2 sm:col-span-1">
                <TextInput
                  label={`第 ${index + 1} 則說話內容`}
                  isLabelHidden
                  value={turn.text}
                  placeholder="說話內容"
                  width="100%"
                  onChange={(newVal) => updateTurn(turn.id, turn.speaker, newVal)}
                />
              </div>
              <Button
                label="刪除"
                variant="ghost"
                className="col-start-2 row-start-1 shrink-0 sm:col-start-auto sm:row-start-auto"
                onClick={() => removeTurn(turn.id)}
              />
            </div>
          ))}
        </div>
        <div className="flex flex-wrap items-center justify-start gap-[16px]">
          <Button label="新增" variant="secondary" className="shrink-0" onClick={() => addTurn()} />
          <Button
            label="貼上對話"
            variant="secondary"
            className="shrink-0"
            onClick={() => setIsPasteOpen(true)}
          />
          <Button
            label="分析"
            variant="primary"
            size="lg"
            className="ml-auto shrink-0"
            isDisabled={!canAnalyze}
            isLoading={isPredicting}
            onClick={() => void handleAnalyze()}
          />
        </div>
      </VStack>

      <Divider className="my-[32px]" />

      <section>
        <VStack gap={4}>
          <Heading level={2}>分析結果</Heading>
          <div aria-live="polite">
            {errorMessage !== null ? (
              <EmptyState title="分析失敗" description={errorMessage} />
            ) : results === null ? (
              <EmptyState title="尚未分析" description="輸入對話內容後點擊分析查看逐則結果" />
            ) : (
              <VStack gap={4}>
                <VStack gap={1}>
                  <Text as="p" type="supporting">
                    百分比為模型信心度，表示模型對各情緒標籤的支持程度。
                  </Text>
                </VStack>
                {results.map((unit, index) => (
                  <ResultCard
                    key={index}
                    speaker={unit.speaker}
                    text={unit.text}
                    predictions={unit.emotions}
                    threshold={threshold}
                  />
                ))}
              </VStack>
            )}
          </div>
        </VStack>
      </section>

      <PasteDialogueDialog
        isOpen={isPasteOpen}
        onOpenChange={setIsPasteOpen}
        onImport={handleImportTurns}
      />
    </>
  );
}
