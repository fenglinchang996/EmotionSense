import { Button } from "@astryxdesign/core/Button";
import { Divider } from "@astryxdesign/core/Divider";
import { EmptyState } from "@astryxdesign/core/EmptyState";
import { Heading } from "@astryxdesign/core/Heading";
import { Text } from "@astryxdesign/core/Text";
import { TextArea } from "@astryxdesign/core/TextArea";
import { VStack } from "@astryxdesign/core/VStack";
import { useState } from "react";

import { useEmbedding } from "../hooks/useEmbedding";
import { usePredictShortText } from "../hooks/usePredictShortText";
import { useThreshold } from "../hooks/useThreshold";
import type { EmbeddingSource, EmotionPrediction } from "../types";
import { ResultCard } from "./ResultCard";

export function ShortTextAnalyzer() {
  const { threshold } = useThreshold();
  const { source } = useEmbedding();
  const [text, setText] = useState("");
  const [predictions, setPredictions] = useState<EmotionPrediction[] | null>(null);
  const [error, setError] = useState<{ message: string; source: EmbeddingSource } | null>(null);

  const { predict, canPredict, isPredicting } = usePredictShortText();
  const errorMessage = error?.source === source ? error.message : null;

  async function handleAnalyze() {
    if (!text.trim() || !canPredict || isPredicting) return;

    setPredictions(null);
    setError(null);
    try {
      const result = await predict(text);
      setPredictions(result.emotions);
    } catch (err) {
      console.error("分析失敗：", err);
      setError({ message: err instanceof Error ? err.message : "分析失敗", source });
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
            setError(null);
          }}
          onKeyDown={(event) => {
            if (event.key !== "Enter" || event.shiftKey || event.nativeEvent.isComposing) return;

            event.preventDefault();
            void handleAnalyze();
          }}
          placeholder="輸入一句文字"
          rows={4}
          width="100%"
        />
        <div className="flex items-center justify-between gap-[16px]">
          <Text as="p" type="supporting" size="base">
            按下 Enter 或點擊分析按鈕進行分析。
          </Text>
          <Button
            label="分析"
            variant="primary"
            size="lg"
            className="shrink-0"
            isDisabled={!text.trim() || !canPredict}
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
            ) : predictions === null ? (
              <EmptyState
                title="尚未分析"
                description="輸入短句後按下 Enter 或點擊分析按鈕查看結果"
              />
            ) : (
              <VStack gap={4}>
                <VStack gap={1}>
                  <Text as="p" type="supporting">
                    百分比為模型信心度，表示模型對各情緒標籤的支持程度。
                  </Text>
                </VStack>
                <ResultCard predictions={predictions} threshold={threshold} />
              </VStack>
            )}
          </div>
        </VStack>
      </section>
    </>
  );
}
