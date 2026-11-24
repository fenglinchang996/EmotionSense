import { useState } from "react";
import { Button } from "@astryxdesign/core/Button";
import { Card } from "@astryxdesign/core/Card";
import { Divider } from "@astryxdesign/core/Divider";
import { EmptyState } from "@astryxdesign/core/EmptyState";
import { Heading } from "@astryxdesign/core/Heading";
import { Text } from "@astryxdesign/core/Text";
import { TextArea } from "@astryxdesign/core/TextArea";
import { VStack } from "@astryxdesign/core/VStack";
import { EMOTION_THRESHOLD } from "../constants";
import { usePredictShortText } from "../hooks/usePredictShortText";
import type { EmotionPrediction } from "../types";
import { EmotionBadges } from "./EmotionBadge";

export function ShortTextAnalyzer() {
  const [text, setText] = useState("");
  const [predictions, setPredictions] = useState<EmotionPrediction[] | null>(
    null,
  );

  const { predict } = usePredictShortText();

  async function handleAnalyze() {
    if (!text.trim()) return;

    setPredictions(null);
    try {
      const result = await predict(text);
      setPredictions(result.emotions);
    } catch (error) {
      console.error("分析失敗：", error);
    }
  }

  return (
    <>
      <VStack gap={3}>
        <TextArea
          id="short-source-text"
          htmlName="source-text"
          label="待分析的短句"
          isLabelHidden
          value={text}
          onChange={(nextText) => {
            setText(nextText);
            setPredictions(null);
          }}
          onKeyDown={(event) => {
            if (
              event.key !== "Enter" ||
              event.shiftKey ||
              event.nativeEvent.isComposing
            )
              return;

            event.preventDefault();
            void handleAnalyze();
          }}
          placeholder="輸入一句文字"
          rows={4}
          width="100%"
        />
        <div className="flex items-center justify-between gap-[16px]">
          <Text as="p" type="supporting">
            Shift＋Enter 換行，Enter 分析。
          </Text>
          <Button
            label="分析"
            variant="primary"
            isDisabled={!text.trim()}
            clickAction={handleAnalyze}
          />
        </div>
      </VStack>

      <Divider className="my-[32px]" />

      <section>
        <VStack gap={4}>
          <Heading level={2}>分析結果</Heading>
          <div aria-live="polite">
            {predictions === null ? (
              <EmptyState
                title="尚未分析"
                description="輸入短句後按下 Enter 或點擊分析查看結果"
                isCompact
              />
            ) : (
              <VStack gap={4}>
                <Card>
                  <EmotionBadges predictions={predictions} />
                </Card>
                <VStack gap={1}>
                  <Text as="p" type="supporting">
                    百分比為模型信心度，表示模型對各情緒標籤的支持程度，不代表情緒分佈比例。
                  </Text>
                  <Text as="p" type="supporting">
                    目前信心度門檻為 {EMOTION_THRESHOLD * 100}%。
                  </Text>
                </VStack>
              </VStack>
            )}
          </div>
        </VStack>
      </section>
    </>
  );
}
