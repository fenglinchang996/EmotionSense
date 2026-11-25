import { Text } from "@astryxdesign/core/Text";
import { EMOTION_THRESHOLD, EMOTIONS } from "../constants";
import type { EmotionPrediction } from "../types";
import { Badge } from "@astryxdesign/core/Badge";

type EmotionBadgeProps = {
  predictions: EmotionPrediction[];
  threshold?: number;
};

export function EmotionBadges({
  predictions,
  threshold = EMOTION_THRESHOLD,
}: EmotionBadgeProps) {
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
        <Badge
          key={item.emotion.id}
          label={`${item.emotion.emoji} ${item.emotion.zh} ${(item.score * 100).toFixed(0)}%`}
        />
      ))}
    </div>
  );
}
