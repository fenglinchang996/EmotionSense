import { Button } from "@astryxdesign/core/Button";
import { Divider } from "@astryxdesign/core/Divider";
import { HStack } from "@astryxdesign/core/HStack";
import { Text } from "@astryxdesign/core/Text";
import { Heading } from "@astryxdesign/core/Heading";
import { TextInput } from "@astryxdesign/core/TextInput";
import { VStack } from "@astryxdesign/core/VStack";
import { EmptyState } from "@astryxdesign/core/EmptyState";
import { useState } from "react";
import { nanoid } from "nanoid";
import type { EmotionPrediction } from "../types";
import { usePredictDialogue } from "../hooks/usePredictDialogue";
import { EMOTION_THRESHOLD } from "../constants";
import { Card } from "@astryxdesign/core/Card";
import { EmotionBadges } from "./EmotionBadge";

type DialogueTurn = {
  id: string;
  speaker: string;
  text: string;
};

type DialogueResult = {
  speaker: string | null | undefined;
  text: string;
  emotions: EmotionPrediction[];
};

export function DialogueAnalyzer() {
  const [dialogue, setDialogue] = useState<DialogueTurn[]>([]);

  const addTurn = () => {
    setDialogue((prevDialogue) => [
      ...prevDialogue,
      { id: nanoid(), speaker: "", text: "" },
    ]);
    setResults(null);
  };

  const removeTurn = (id: string) => {
    setDialogue((prevDialogue) =>
      prevDialogue.filter((turn) => turn.id !== id),
    );
    setResults(null);
  };

  const updateTurn = (id: string, newSpeaker: string, newText: string) => {
    setDialogue((prevDialogue) =>
      prevDialogue.map((turn) =>
        turn.id === id ? { ...turn, speaker: newSpeaker, text: newText } : turn,
      ),
    );
    setResults(null);
  };

  const [results, setResults] = useState<DialogueResult[] | null>(null);
  const { predict } = usePredictDialogue();

  const validTurns = dialogue.filter(
    (turn) => turn.speaker.trim() !== "" && turn.text.trim() !== "",
  );

  async function handleAnalyze() {
    if (validTurns.length === 0) return;
    setResults(null);
    try {
      const texts = validTurns.map((turn) => turn.text.trim());
      const speakers = validTurns.map((turn) => turn.speaker.trim());
      const response = await predict(texts, speakers);
      setResults(
        response.units.map((unit) => ({
          speaker: unit.speaker,
          text: unit.text,
          emotions: unit.emotions,
        })),
      );
    } catch (error) {
      console.error("分析失敗：", error);
    }
  }

  return (
    <>
      <VStack gap={3}>
        <Text as="p" type="supporting">
          依序填寫說話者與內容，同一位說話者請使用相同名稱。
        </Text>
        <VStack gap={2}>
          {dialogue.map((turn, index) => (
            <HStack key={turn.id} gap={2}>
              <TextInput
                label={`第 ${index + 1} 則說話者`}
                isLabelHidden
                value={turn.speaker}
                placeholder="說話者"
                onChange={(newVal) => updateTurn(turn.id, newVal, turn.text)}
              />
              <div className="flex-1">
                <TextInput
                  label={`第 ${index + 1} 則說話內容`}
                  isLabelHidden
                  value={turn.text}
                  placeholder="說話內容"
                  onChange={(newVal) =>
                    updateTurn(turn.id, turn.speaker, newVal)
                  }
                />
              </div>
              <Button
                label="刪除"
                variant="ghost"
                onClick={() => removeTurn(turn.id)}
              />
            </HStack>
          ))}
        </VStack>
        <div className="flex items-center justify-between gap-[16px]">
          <Button label="新增" variant="secondary" onClick={() => addTurn()} />
          <Button label="分析" variant="primary" clickAction={handleAnalyze} />
        </div>
      </VStack>

      <Divider className="my-[32px]" />

      <section>
        <VStack gap={4}>
          <Heading level={2}>分析結果</Heading>
          <div aria-live="polite">
            {results === null ? (
              <EmptyState
                title="尚未分析"
                description="輸入對話內容後點擊分析查看逐則結果"
                isCompact
              />
            ) : (
              <VStack gap={4}>
                <VStack gap={1}>
                  <Text as="p" type="supporting">
                    百分比為模型信心度，表示模型對各情緒標籤的支持程度，不代表情緒分佈比例。
                  </Text>
                  <Text as="p" type="supporting">
                    目前信心度門檻為 {EMOTION_THRESHOLD * 100}%。
                  </Text>
                </VStack>
                {results.map((unit, index) => (
                  <Card key={index}>
                    <VStack gap={2}>
                      <Text as="p" weight="semibold">
                        {unit.speaker}
                      </Text>
                      <Text as="p">{unit.text}</Text>
                      <EmotionBadges predictions={unit.emotions} />
                    </VStack>
                  </Card>
                ))}
              </VStack>
            )}
          </div>
        </VStack>
      </section>
    </>
  );
}
