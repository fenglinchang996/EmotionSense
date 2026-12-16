import { Text } from "@astryxdesign/core/Text";
import { Token } from "@astryxdesign/core/Token";

import { EMOTIONS } from "../constants";
import type { EmotionPrediction } from "../types";

type EmotionBadgeProps = {
  predictions: EmotionPrediction[];
  threshold: number;
};

export function EmotionBadges({ predictions, threshold }: EmotionBadgeProps) {
  const emotions = predictions
    .filter((item) => item.score >= threshold)
    .map((prediction) => {
      const emotion = EMOTIONS.find((item) => item.id === prediction.id);
      if (!emotion) return undefined;
      return { emotion, score: prediction.score };
    })
    .filter((item) => item !== undefined);

  return (
    <div className="flex min-h-[32px] flex-wrap items-center gap-[8px]">
      {emotions.length === 0 ? (
        <Text as="p" color="secondary">
          無法明確判斷情緒
        </Text>
      ) : (
        emotions.map((item) => (
          <Token
            key={item.emotion.id}
            size="lg"
            style={{
              height: "auto",
              paddingBlock: "4px",
              paddingInline: "10px",
              fontSize: "var(--font-size-base)",
            }}
            icon={<Text>{item.emotion.emoji}</Text>}
            label={item.emotion.display.join(" | ")}
            endContent={<Text hasTabularNumbers>{`${(item.score * 100).toFixed(0)}%`}</Text>}
          />
        ))
      )}
    </div>
  );
}
