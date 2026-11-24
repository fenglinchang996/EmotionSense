import { useState } from "react";
import { Heading } from "@astryxdesign/core/Heading";
import { SegmentedControl, SegmentedControlItem } from "@astryxdesign/core/SegmentedControl";
import { Text } from "@astryxdesign/core/Text";
import { VStack } from "@astryxdesign/core/VStack";
import { LongTextAnalyzer } from "./components/LongTextAnalyzer";
import { ShortTextAnalyzer } from "./components/ShortTextAnalyzer";

function App() {
  const [mode, setMode] = useState<"short" | "long">("short");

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
                if (nextMode !== "short" && nextMode !== "long") return;
                setMode(nextMode);
              }}
              label="分析模式"
            >
              <SegmentedControlItem value="short" label="短句" />
              <SegmentedControlItem value="long" label="文章" />
            </SegmentedControl>

            {mode === "short" ? <ShortTextAnalyzer /> : <LongTextAnalyzer />}
          </VStack>
        </section>
      </main>
    </div>
  );
}

export default App;
