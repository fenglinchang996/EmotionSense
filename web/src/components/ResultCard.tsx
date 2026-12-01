import { Button } from "@astryxdesign/core/Button";
import { Card } from "@astryxdesign/core/Card";
import { Collapsible } from "@astryxdesign/core/Collapsible";
import { Divider } from "@astryxdesign/core/Divider";
import { ProgressBar } from "@astryxdesign/core/ProgressBar";
import { Text } from "@astryxdesign/core/Text";
import { VStack } from "@astryxdesign/core/VStack";
import { useState } from "react";

import { EMOTIONS } from "../constants";
import type { EmotionPrediction } from "../types";
import { EmotionBadges } from "./EmotionBadge";

const DEFAULT_VISIBLE_COUNT = 5;

type ResultCardProps = {
  speaker?: string | null;
  text?: string;
  predictions: EmotionPrediction[];
  threshold: number;
};

export function ResultCard({ speaker, text, predictions, threshold }: ResultCardProps) {
  const [showAll, setShowAll] = useState(false);

  const rankedEmotions = predictions
    .map((prediction) => {
      const emotion = EMOTIONS.find((item) => item.id === prediction.id);
      if (!emotion) return undefined;
      return { emotion, score: prediction.score };
    })
    .filter((item) => item !== undefined);

  const aboveCount = rankedEmotions.filter((item) => item.score >= threshold).length;
  const defaultCount = Math.max(DEFAULT_VISIBLE_COUNT, aboveCount);
  const visibleEmotions = showAll ? rankedEmotions : rankedEmotions.slice(0, defaultCount);
  const hasMore = rankedEmotions.length > defaultCount;

  const thresholdPercent = Math.round(threshold * 100);
  const thresholdMarks = [{ value: thresholdPercent, label: `門檻 ${thresholdPercent}%` }];

  return (
    <Card>
      <Collapsible
        defaultIsOpen={false}
        trigger={
          <VStack gap={2} className="w-full text-left">
            {speaker && (
              <Text as="p" weight="semibold">
                {speaker}
              </Text>
            )}
            {text && (
              <Text as="p" className="whitespace-pre-wrap">
                {text}
              </Text>
            )}
            <EmotionBadges predictions={predictions} threshold={threshold} />
          </VStack>
        }
      >
        <Divider className="my-[16px]" />
        <VStack gap={4}>
          {visibleEmotions.map((item) => {
            const percent = Math.round(item.score * 100);
            const isAbove = item.score >= threshold;
            return (
              <VStack key={item.emotion.id} gap={1}>
                <ProgressBar
                  label={`${item.emotion.emoji} ${item.emotion.display.join(" | ")}`}
                  value={percent}
                  hasValueLabel
                  variant={isAbove ? "success" : "neutral"}
                  marks={thresholdMarks}
                />
                <Text as="p" type="supporting">
                  {item.emotion.definition}
                </Text>
              </VStack>
            );
          })}
          {hasMore && (
            <div className="flex justify-end">
              <Button
                label={showAll ? `顯示較少` : `顯示全部`}
                variant="ghost"
                size="sm"
                onClick={() => setShowAll((prev) => !prev)}
              />
            </div>
          )}
        </VStack>
      </Collapsible>
    </Card>
  );
}
