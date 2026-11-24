import type { Emotion } from "./types";

export const EMOTIONS: Emotion[] = [
  { id: "admiration", zh: "欽佩", en: "Admiration", emoji: "🤩" },
  { id: "amusement", zh: "有趣", en: "Amusement", emoji: "😄" },
  { id: "anger", zh: "憤怒", en: "Anger", emoji: "😠" },
  { id: "annoyance", zh: "煩躁", en: "Annoyance", emoji: "😒" },
  { id: "approval", zh: "認同", en: "Approval", emoji: "👍" },
  { id: "caring", zh: "關懷", en: "Caring", emoji: "🫶" },
  { id: "confusion", zh: "困惑", en: "Confusion", emoji: "🤔" },
  { id: "curiosity", zh: "好奇", en: "Curiosity", emoji: "😯" },
  { id: "desire", zh: "渴望", en: "Desire", emoji: "🤞" },
  { id: "disappointment", zh: "失望", en: "Disappointment", emoji: "😞" },
  { id: "disapproval", zh: "否定", en: "Disapproval", emoji: "👎" },
  { id: "disgust", zh: "厭惡", en: "Disgust", emoji: "🤢" },
  { id: "embarrassment", zh: "尷尬", en: "Embarrassment", emoji: "😳" },
  { id: "excitement", zh: "興奮", en: "Excitement", emoji: "🤗" },
  { id: "fear", zh: "恐懼", en: "Fear", emoji: "😨" },
  { id: "gratitude", zh: "感激", en: "Gratitude", emoji: "🙏" },
  { id: "grief", zh: "悲痛", en: "Grief", emoji: "😭" },
  { id: "joy", zh: "喜悅", en: "Joy", emoji: "😊" },
  { id: "love", zh: "喜愛", en: "Love", emoji: "❤️" },
  { id: "nervousness", zh: "緊張", en: "Nervousness", emoji: "😰" },
  { id: "optimism", zh: "樂觀", en: "Optimism", emoji: "🌤️" },
  { id: "pride", zh: "自豪", en: "Pride", emoji: "😎" },
  { id: "realization", zh: "了解", en: "Realization", emoji: "💡" },
  { id: "relief", zh: "放鬆", en: "Relief", emoji: "😌" },
  { id: "remorse", zh: "懊悔", en: "Remorse", emoji: "😔" },
  { id: "sadness", zh: "悲傷", en: "Sadness", emoji: "😢" },
  { id: "surprise", zh: "驚訝", en: "Surprise", emoji: "😲" },
  { id: "neutral", zh: "中性", en: "Neutral", emoji: "😐" },
];

export const EMOTION_THRESHOLD = 0.35;
