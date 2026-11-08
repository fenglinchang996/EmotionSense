import "./App.css";
import { useState } from "react";
import type { PredictResponse } from "./types";
import { EMOTIONS } from "./constants";
import { usePredictShortText } from "./hooks/usePredictShortText";

const inputTextAreaStyle =
  "block min-h-[200px] w-full resize-none" +
  " " +
  "scrollbar-thin scrollbar-thumb-gray-300 scrollbar-track-transparent" +
  " " +
  "rounded-[8px] border border-gray-300 p-[16px]";

const EMOTION_THRESHOLD = 0.35;

function App() {
  const [text, setText] = useState("");
  const [predictionResult, setPredictionResult] = useState<PredictResponse | null>(null);

  const emotions = (predictionResult?.emotions ?? [])
    .filter((item) => item.score >= EMOTION_THRESHOLD)
    .map((matchedPrediction) => {
      const emotion = EMOTIONS.find((emotion) => emotion.id === matchedPrediction.id);
      if (!emotion) return undefined;
      return { emotion, score: matchedPrediction.score };
    })
    .filter((item) => item !== undefined);

  const { predict } = usePredictShortText();

  async function handleAnalyze() {
    const trimText = text.trim();
    if (!trimText) return;
    setPredictionResult(null);
    try {
      const result = await predict(text);
      setPredictionResult(result);
    } catch (error) {
      console.error("分析失敗： ", error);
    }
  }

  return (
    <div className="mx-auto min-h-screen p-[16px]">
      <header className="text-[36px]">EmotionSense</header>
      <main className="my-[32px]">
        <h1 className="text-[28px]">文本情緒分析</h1>
        <p className="text-gray-500">看看文字表達了哪些情緒。</p>
        <section className="mt-[24px]">
          <textarea
            id="source-text"
            value={text}
            onChange={(event) => {
              setText(event.target.value);
              setPredictionResult(null);
            }}
            onKeyDown={(event) => {
              if (event.key !== "Enter" || event.shiftKey || event.nativeEvent.isComposing) return;

              event.preventDefault();
              handleAnalyze();
            }}
            aria-label="待分析的文本"
            className={inputTextAreaStyle}
            name="source-text"
            placeholder="輸入一段文字"
          />
          <div className="my-[12px] flex justify-end">
            <button
              type="button"
              className="min-h-[42px] min-w-[120px] cursor-pointer rounded-[8px] bg-blue-600 px-[12px] py-[8px] text-white disabled:bg-gray-300"
              disabled={!text.trim()}
              onClick={handleAnalyze}
            >
              分析
            </button>
          </div>
        </section>
        <section className="my-[32px] border-t border-gray-200 py-[24px]">
          <h2 className="text-[18px]">分析結果</h2>
          <div className="my-[12px] text-[24px]">
            {emotions.length > 0 ? (
              <div>
                {emotions.map((item) => (
                  <p key={item.emotion.id}>
                    {`${item.emotion.emoji} ${item.emotion.zh} ${(item.score * 100).toFixed(0)}%`}
                  </p>
                ))}
                <div className="py-[12px] text-[16px] text-gray-500">
                  <p>百分比為模型信心度，表示模型對各情緒標籤的支持程度，不代表情緒分佈比例。</p>
                  <p>目前信心度門檻為 {EMOTION_THRESHOLD * 100}%。</p>
                </div>
              </div>
            ) : (
              <span className="text-gray-500">
                {predictionResult === null ? "尚未分析" : "無法明確判斷情緒"}
              </span>
            )}
          </div>
        </section>
      </main>
    </div>
  );
}

export default App;
