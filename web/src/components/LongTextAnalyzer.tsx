import { Button } from "@astryxdesign/core/Button";
import { Divider } from "@astryxdesign/core/Divider";
import { EmptyState } from "@astryxdesign/core/EmptyState";
import { Heading } from "@astryxdesign/core/Heading";
import { Text } from "@astryxdesign/core/Text";
import { TextArea } from "@astryxdesign/core/TextArea";
import { VStack } from "@astryxdesign/core/VStack";
import { useState } from "react";

import { usePredictLongText } from "../hooks/usePredictLongText";
import { useThreshold } from "../hooks/useThreshold";
import type { EmotionPrediction } from "../types";
import { splitArticleIntoSentence } from "../utils/splitArticle";
import { ResultCard } from "./ResultCard";

type ArticleUnitResult = {
  text: string;
  emotions: EmotionPrediction[];
};

export function LongTextAnalyzer() {
  const { threshold } = useThreshold();
  const [text, setText] = useState("");
  const [units, setUnits] = useState<ArticleUnitResult[] | null>(null);

  const { predict } = usePredictLongText();

  async function handleAnalyze() {
    const sentences = splitArticleIntoSentence(text);
    if (sentences.length === 0) return;

    setUnits(null);
    try {
      const result = await predict(sentences);
      setUnits(
        sentences.map((sentence, index) => ({
          text: sentence,
          emotions: result.units[index].emotions,
        })),
      );
    } catch (error) {
      console.error("分析失敗：", error);
    }
  }

  return (
    <>
      <VStack gap={3}>
        <TextArea
          id="long-source-text"
          htmlName="source-text"
          label="待分析的文章"
          isLabelHidden
          value={text}
          onChange={(nextText) => {
            setText(nextText);
            setUnits(null);
          }}
          onKeyDown={(event) => {
            if (event.key !== "Enter" || event.shiftKey || event.nativeEvent.isComposing) return;

            event.preventDefault();
            void handleAnalyze();
          }}
          placeholder="輸入一段文章"
          rows={8}
          width="100%"
        />
        <div className="flex items-center justify-between gap-[16px]">
          <Text as="p" type="supporting" size="base">
            <span>系統會根據標點符號與換行自動切句進行分析。</span>
            <span>Shift＋Enter 換行，Enter 分析。</span>
          </Text>
          <Button
            label="分析"
            variant="primary"
            size="lg"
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
            {units === null ? (
              <EmptyState
                title="尚未分析"
                description="輸入文章後按下 Enter 或點擊分析按鈕查看結果"
              />
            ) : (
              <VStack gap={4}>
                <VStack gap={1}>
                  <Text as="p" type="supporting">
                    百分比為模型信心度，表示模型對各情緒標籤的支持程度，不代表情緒分佈比例。
                  </Text>
                </VStack>
                {units.map((unit, index) => (
                  <ResultCard
                    key={index}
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
    </>
  );
}
