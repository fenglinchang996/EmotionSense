export type Emotion = {
  id: string;
  zh: string;
  en: string;
  emoji: string;
};

export type EmotionPrediction = {
  id: string;
  score: number;
};

export type PredictResponse = {
  emotions: EmotionPrediction[];
};

export type UnitPrediction = {
  text: string;
  emotions: EmotionPrediction[];
};

export type LongTextPredictResponse = {
  units: UnitPrediction[];
};
