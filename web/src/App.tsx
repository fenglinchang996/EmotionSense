import { Divider } from "@astryxdesign/core/Divider";
import { Heading } from "@astryxdesign/core/Heading";
import { HStack } from "@astryxdesign/core/HStack";
import { SegmentedControl, SegmentedControlItem } from "@astryxdesign/core/SegmentedControl";
import { Slider } from "@astryxdesign/core/Slider";
import { Text } from "@astryxdesign/core/Text";
import { VStack } from "@astryxdesign/core/VStack";
import { useState } from "react";

import { DialogueAnalyzer } from "./components/DialogueAnalyzer";
import { EmbeddingSourceControl } from "./components/EmbeddingSourceControl";
import { EmbeddingStatusNotice } from "./components/EmbeddingStatusNotice";
import { LongTextAnalyzer } from "./components/LongTextAnalyzer";
import { ShortTextAnalyzer } from "./components/ShortTextAnalyzer";
import { usePrediction } from "./hooks/usePrediction";
import { useThreshold } from "./hooks/useThreshold";

function App() {
  const [mode, setMode] = useState<"snippet" | "article" | "dialogue">("snippet");
  const { isPredicting } = usePrediction();
  const { threshold, setThreshold } = useThreshold();

  return (
    <div className="mx-auto min-h-screen max-w-3xl p-[16px]">
      <header>
        <HStack
          gap={2}
          justify="between"
          align="center"
          wrap="wrap"
          minHeight="var(--size-element-sm)"
        >
          <Heading level={3}>EmotionSense</Heading>
          <EmbeddingSourceControl />
        </HStack>
      </header>
      <Divider className="mt-[12px]" />
      <main className="mt-[24px] mb-[32px]">
        <VStack gap={2}>
          <Heading level={1}>文本情緒分析</Heading>
          <Text as="p" color="secondary">
            看看文字表達了哪些情緒。
          </Text>
        </VStack>
        <section className="mt-[24px]">
          <VStack gap={4}>
            <div className="flex flex-col gap-[16px] sm:flex-row sm:items-center sm:justify-between">
              <div className="w-full sm:w-auto sm:shrink-0">
                <SegmentedControl
                  value={mode}
                  onChange={(nextMode) => {
                    if (nextMode !== "snippet" && nextMode !== "article" && nextMode !== "dialogue")
                      return;
                    setMode(nextMode);
                  }}
                  size="lg"
                  layout="fill"
                  label="分析模式"
                  isDisabled={isPredicting}
                >
                  <SegmentedControlItem value="snippet" label="短句" />
                  <SegmentedControlItem value="article" label="文章" />
                  <SegmentedControlItem value="dialogue" label="對話" />
                </SegmentedControl>
              </div>
              <div className="w-full sm:w-[200px] sm:shrink-0">
                <Slider
                  label="信心度門檻"
                  value={threshold}
                  onChange={(val: number) => setThreshold(val)}
                  min={0.1}
                  max={0.9}
                  step={0.05}
                  valueDisplay="text"
                  formatValue={(value) => `${(value * 100).toFixed(0)}%`}
                  width="100%"
                />
              </div>
            </div>
            {mode === "snippet" && <ShortTextAnalyzer />}
            {mode === "article" && <LongTextAnalyzer />}
            {mode === "dialogue" && <DialogueAnalyzer />}
          </VStack>
        </section>
      </main>
      <EmbeddingStatusNotice />
    </div>
  );
}

export default App;
