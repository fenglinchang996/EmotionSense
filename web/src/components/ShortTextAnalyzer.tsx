import { Banner } from "@astryxdesign/core/Banner";
import { Button } from "@astryxdesign/core/Button";
import { Divider } from "@astryxdesign/core/Divider";
import { EmptyState } from "@astryxdesign/core/EmptyState";
import { Heading } from "@astryxdesign/core/Heading";
import { Text } from "@astryxdesign/core/Text";
import { TextArea } from "@astryxdesign/core/TextArea";
import { VStack } from "@astryxdesign/core/VStack";
import { useState } from "react";

import { usePredictShortText } from "../hooks/usePredictShortText";
import { useThreshold } from "../hooks/useThreshold";
import type { EmotionPrediction } from "../types";
import { ResultCard } from "./ResultCard";

export function ShortTextAnalyzer() {
  const { threshold } = useThreshold();
  const [text, setText] = useState("");
  const [predictions, setPredictions] = useState<EmotionPrediction[] | null>(null);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  const { predict, canPredict, isPredicting } = usePredictShortText();

  async function handleAnalyze() {
    if (!text.trim() || !canPredict || isPredicting) return;

    setPredictions(null);
    setErrorMessage(null);
    try {
      const result = await predict(text);
      setPredictions(result.emotions);
    } catch (error) {
      console.error("分析失敗：", error);
      setErrorMessage(error instanceof Error ? error.message : "分析失敗");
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
            setErrorMessage(null);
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
              <Banner status="error" title="分析失敗" description={errorMessage} />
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
