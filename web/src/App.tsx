import { useState } from "react";
import { Heading } from "@astryxdesign/core/Heading";
import {
  SegmentedControl,
  SegmentedControlItem,
} from "@astryxdesign/core/SegmentedControl";
import { Text } from "@astryxdesign/core/Text";
import { VStack } from "@astryxdesign/core/VStack";
import { LongTextAnalyzer } from "./components/LongTextAnalyzer";
import { ShortTextAnalyzer } from "./components/ShortTextAnalyzer";
import { DialogueAnalyzer } from "./components/DialogueAnalyzer";

function App() {
  const [mode, setMode] = useState<"snippet" | "article" | "dialogue">(
    "snippet",
  );

  return (
    <div className="mx-auto min-h-screen p-[16px]">
      <header>
        <Text as="span" type="large" weight="semibold">
          EmotionSense
        </Text>
      </header>
      <main className="my-[32px]">
        <VStack gap={2}>
          <Heading level={1}>文本情緒分析</Heading>
          <Text as="p" color="secondary">
            看看文字表達了哪些情緒。
          </Text>
        </VStack>
        <section className="mt-[24px]">
          <VStack gap={4}>
            <SegmentedControl
              value={mode}
              onChange={(nextMode) => {
                if (
                  nextMode !== "snippet" &&
                  nextMode !== "article" &&
                  nextMode !== "dialogue"
                )
                  return;
                setMode(nextMode);
              }}
              label="分析模式"
            >
              <SegmentedControlItem value="snippet" label="短句" />
              <SegmentedControlItem value="article" label="文章" />
              <SegmentedControlItem value="dialogue" label="對話" />
            </SegmentedControl>
            {mode === "snippet" && <ShortTextAnalyzer />}
            {mode === "article" && <LongTextAnalyzer />}
            {mode === "dialogue" && <DialogueAnalyzer />}
          </VStack>
        </section>
      </main>
    </div>
  );
}

export default App;
