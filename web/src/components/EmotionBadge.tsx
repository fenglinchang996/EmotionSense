import { Text } from "@astryxdesign/core/Text";
import { Token } from "@astryxdesign/core/Token";

import { EMOTION_THRESHOLD, EMOTIONS } from "../constants";
import type { EmotionPrediction } from "../types";

type EmotionBadgeProps = {
  predictions: EmotionPrediction[];
  threshold?: number;
};

export function EmotionBadges({ predictions, threshold = EMOTION_THRESHOLD }: EmotionBadgeProps) {
  const emotions = predictions
    .filter((item) => item.score >= threshold)
    .map((prediction) => {
      const emotion = EMOTIONS.find((item) => item.id === prediction.id);
      if (!emotion) return undefined;
      return { emotion, score: prediction.score };
    })
    .filter((item) => item !== undefined);

  if (emotions.length === 0) {
    return (
      <Text as="p" color="secondary">
        無法明確判斷情緒
      </Text>
    );
  }

  return (
    <div className="flex flex-wrap gap-[8px]">
      {emotions.map((item) => (
        <Token
          key={item.emotion.id}
          size="lg"
          className="px-[8px] py-[8px] text-base"
          icon={<Text size="lg">{item.emotion.emoji}</Text>}
          label={item.emotion.zh}
          endContent={<Text hasTabularNumbers>{`${(item.score * 100).toFixed(0)}%`}</Text>}
        />
      ))}
    </div>
  );
}
