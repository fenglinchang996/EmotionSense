import "./App.css";
import { useState } from "react";
import type { Emotion } from "./types";
import { EMOTIONS } from "./constants";
import { usePredictShortText } from "./hooks/usePredictShortText";

const inputTextAreaStyle =
  "block min-h-[200px] w-full resize-none" +
  " " +
  "scrollbar-thin scrollbar-thumb-gray-300 scrollbar-track-transparent" +
  " " +
  "rounded-[8px] border border-gray-300 p-[16px]";

function App() {
  const [text, setText] = useState("");
  const [emotions, setEmotions] = useState<Emotion[] | null>(null);

  const { predict } = usePredictShortText();

  async function handleAnalyze() {
    const trimText = text.trim();
    if (!trimText) return;
    setEmotions(null);
    try {
      const result = await predict(text);
      const emotionIds = result?.emotions?.map((item) => item.id);
      if (emotionIds.length !== 0) {
        const emotions = emotionIds
          .map((id) => EMOTIONS.find((item) => item.id === id))
          .filter((item) => item !== undefined);
        setEmotions(emotions);
      }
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
              setEmotions(null);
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
          <p className="my-[12px] text-[24px]">
            {emotions && emotions.length > 0 ? (
              <span>{emotions.map((item) => `${item.zh}  ${item.emoji}`).join(" ")}</span>
            ) : (
              <span className="text-gray-500">尚未分析</span>
            )}
          </p>
        </section>
      </main>
    </div>
  );
}

export default App;
