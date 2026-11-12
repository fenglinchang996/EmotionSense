import "./App.css";
import { useState } from "react";
import type { UnitPrediction } from "./types";
import { EMOTIONS } from "./constants";
import { usePredictShortText } from "./hooks/usePredictShortText";
import { usePredictLongText } from "./hooks/usePredictLongText";

const inputTextAreaStyle =
  "block min-h-[200px] w-full resize-none" +
  " " +
  "scrollbar-thin scrollbar-thumb-gray-300 scrollbar-track-transparent" +
  " " +
  "rounded-[8px] border border-gray-300 p-[16px]";

const EMOTION_THRESHOLD = 0.35;

function App() {
  const [mode, setMode] = useState<"short" | "long">("short");
  const [text, setText] = useState("");
  const [units, setUnits] = useState<UnitPrediction[] | null>(null);

  const { predict: predictShortText } = usePredictShortText();
  const { predict: predictLongText } = usePredictLongText();

  async function handleAnalyze() {
    if (!text.trim()) return;

    setUnits(null);
    try {
      if (mode === "short") {
        const result = await predictShortText(text);
        setUnits([{ text, emotions: result.emotions }]);
      } else {
        const result = await predictLongText(text);
        setUnits(result.units);
      }
    } catch (error) {
      console.error("分析失敗：", error);
    }
  }

  return (
    <div className="mx-auto min-h-screen p-[16px]">
      <header className="text-[36px]">EmotionSense</header>
      <main className="my-[32px]">
        <h1 className="text-[28px]">文本情緒分析</h1>
        <p className="text-gray-500">看看文字表達了哪些情緒。</p>
        <section className="mt-[24px]">
          <label className="mb-[12px] flex items-center gap-[8px]">
            分析模式
            <select
              value={mode}
              onChange={(event) => {
                const nextMode = event.target.value;
                if (nextMode !== "short" && nextMode !== "long") return;

                setMode(nextMode);
                setUnits(null);
              }}
              className="cursor-pointer appearance-none rounded-[8px] border border-gray-300 px-[12px] py-[8px]"
            >
              <option value="short">短文本</option>
              <option value="long">長文本（逐行分析）</option>
            </select>
          </label>
          <textarea
            id="source-text"
            value={text}
            onChange={(event) => {
              setText(event.target.value);
              setUnits(null);
            }}
            onKeyDown={(event) => {
              if (event.key !== "Enter" || event.shiftKey || event.nativeEvent.isComposing) return;

              event.preventDefault();
              void handleAnalyze();
            }}
            aria-label="待分析的文本"
            className={inputTextAreaStyle}
            name="source-text"
            placeholder="輸入一段文字"
          />
          <p className="mt-[8px] text-sm text-gray-500">
            {mode === "long" ? "每個非空白行為一個分析單位。" : ""}
            Shift＋Enter 換行，Enter 分析。
          </p>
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
          <div className="my-[12px]" aria-live="polite">
            {units === null ? (
              <p className="text-gray-500">尚未分析</p>
            ) : (
              <>
                {units.map((unit, index) => {
                  const emotions = unit.emotions
                    .filter((item) => item.score >= EMOTION_THRESHOLD)
                    .map((prediction) => {
                      const emotion = EMOTIONS.find((item) => item.id === prediction.id);
                      if (!emotion) return undefined;
                      return { emotion, score: prediction.score };
                    })
                    .filter((item) => item !== undefined);

                  return (
                    <div key={index} className="mb-[24px] text-[24px]">
                      {mode === "long" && (
                        <p className="mb-[8px] whitespace-pre-wrap">{unit.text}</p>
                      )}
                      {emotions.length > 0 ? (
                        emotions.map((item) => (
                          <p key={item.emotion.id}>
                            {`${item.emotion.emoji} ${item.emotion.zh} ${(item.score * 100).toFixed(0)}%`}
                          </p>
                        ))
                      ) : (
                        <p className="text-gray-500">無法明確判斷情緒</p>
                      )}
                    </div>
                  );
                })}
                <div className="py-[12px] text-[16px] text-gray-500">
                  <p>百分比為模型信心度，表示模型對各情緒標籤的支持程度，不代表情緒分佈比例。</p>
                  <p>目前信心度門檻為 {EMOTION_THRESHOLD * 100}%。</p>
                </div>
              </>
            )}
          </div>
        </section>
      </main>
    </div>
  );
}

export default App;
