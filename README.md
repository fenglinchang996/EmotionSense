<h1 align="center">EmotionSense</h1>

<p align="center">
  <img src="docs/images/demo.png" alt="EmotionSense 網站介面" width="720">
</p>

<p align="center">
  <a href="https://emotion-sense.feng-lin.info">https://emotion-sense.feng-lin.info</a>
</p>

## 簡介

EmotionSense 是文本多標籤情緒分析專案與網站。分類模型以英文語料訓練，繁體中文輸入透過 EmbeddingGemma 2 進行零樣本跨語言遷移（zero-shot cross-lingual transfer），支援三種文本型態：

- **短文本**：以整則短文本為單一判斷單位（即使含數句也不切分），輸出整體多標籤結果。
- **文章**：以散文、評論、心得、日記與一般文章為主，在全文語境下逐句輸出多標籤結果。
- **對話**：保留說話者與發言順序，在對話語境下逐筆發言輸出多標籤結果。

## 網站使用流程

基本互動流程為「**選擇短句、文章或對話 → 輸入原文 → 分析 → 查看結果**」：

1. 使用者選擇短句、文章或對話入口並輸入原文（UI 以「短句」引導輸入簡短文字，對應短文本模型；對話入口可一併指定各則發言的說話者）。
2. 送出分析後，後端依入口呼叫對應的 Predictor：短句入口回傳整筆標籤，文章與對話入口回傳逐句或逐發言的多標籤結果。
3. 介面於每筆文字旁顯示主要情緒標籤，點擊可展開完整標籤與分數，並可隨時修改原文重新分析。

## 模型架構與推論模式

三種型態共用同一套 EmbeddingGemma 2 嵌入模型，分為短文本與長文本兩套訓練流程：

- **短文本任務（`tasks/short_text/`）**：將整筆短文本編成單一向量，送入多層感知器（MLP）分類器。
- **長文本任務（`tasks/long_text/`）**：以 Transformer Encoder 處理序列上下文，涵蓋兩種模式：
  - **文章（`article`）**：將全文各句子的向量依序排列，結合位置資訊送入模型逐句分類。
  - **對話（`dialogue`）**：將個別發言向量依序排列，結合位置資訊與說話者關係偏置逐筆發言分類。

網站支援兩種推論模式：

- **伺服器端編碼**（介面上的「伺服器」模式）：原文直接送至後端，由伺服器端載入的 EmbeddingGemma 2 編碼後呼叫對應分類器分類。
- **瀏覽器端編碼**（介面上的「本機」模式）：前端透過 [`@litert-lm/core`](https://developers.google.com/edge/litert-lm/embedding_models) 在 Web Worker 載入輕量版 EmbeddingGemma 2（`embeddinggemma-2-text-270m-litert-lm`），於瀏覽器端計算向量後，僅將向量送至後端分類端點推論，原文不離開瀏覽器。

## 分類與評估原則

- **標註與訓練分開**：標註階段統一使用 40 個情緒標籤（定義見[完整情緒分類](taxonomy/taxonomy-fine.md)）並保留來源原標籤供回查；訓練時再透過[分類對應](taxonomy/taxonomy-map.md#分類對應)對應為實際輸出標籤（目前正式模型輸出 27 個情緒標籤）。
- **評估指標**：評估各標籤結果的 Precision / Recall / F1 分數，涵蓋整體 Micro／Macro 指標。
- **語言與評估範圍**：現行訓練與測試集皆為英文語料（GoEmotions、Blog-1K、DailyDialog、EmoryNLP），目前沒有繁體中文測試集，繁體中文推論需要依靠 EmbeddingGemma 2 的零樣本跨語言遷移能力。

## 模型評估結果

以下為三個正式部署模型在英文測試集上的 Macro Precision / Recall / F1 指標，搭配 GoEmotions 情緒分析論文結果作為比較參考：

| 模型                                   | 測試集                              | 單位數 | Threshold | Macro Precision | Macro Recall | Macro F1 |
| -------------------------------------- | ----------------------------------- | -----: | --------: | --------------: | -----------: | -------: |
| BERT（GoEmotions 論文）\*              | GoEmotions（官方測試集）            |  5,427 |         — |            0.40 |         0.63 |     0.46 |
| **短文本**（MLP, Weighted BCE）        | GoEmotions                          |  5,385 |       0.5 |            0.42 |         0.61 |     0.49 |
| **文章**（Transformer Encoder）        | Blog-1K + GoEmotions                | 50,067 |       0.4 |            0.63 |         0.42 |     0.49 |
| **對話**（Transformer + Speaker Bias） | DailyDialog + GoEmotions + EmoryNLP | 13,847 |       0.4 |            0.60 |         0.46 |     0.51 |

\* 來源：Demszky et al. (2020), Table 4。論文採取 28 類情緒標籤且未註明門檻（官方程式預設 0.3）；本專案將 `grief` 合併至 `sadness`（27 類情緒標籤）並將部分重複資料移除。

## 本機開發與啟動

本儲存庫**不含原始語料、標註資料與已訓練模型檔**（授權原因見[模型說明](MODEL_CARD.md)）。要查看展示結果，請直接造訪[EmotionSense](https://emotion-sense.feng-lin.info)；若要在開發機完整啟動服務，需先匯出嵌入模型 `embeddinggemma-2-text` 並依[語料與標註處理](data/README.md)與[任務文件](tasks/README.md)自行訓練產出三個分類器模型檔。

環境需求：Python、Node.js、[uv](https://docs.astral.sh/uv/)、[pnpm](https://pnpm.io/)。

1. 安裝套件：

   ```bash
   uv sync
   pnpm --dir web install
   ```

2. 匯出嵌入模型並準備分類器模型檔：

   ```bash
   uv run python -m utils.embeddinggemma
   ```

   後端啟動時會載入 `artifacts/embeddinggemma-2-text/` 與以下三個模型檔：
   - `artifacts/short_text_go_compact_v2_weighted.pt`
   - `artifacts/long_text/article/final/checkpoint.pt`
   - `artifacts/long_text/dialogue/final/checkpoint.pt`

3. 啟動開發伺服器（另開兩個終端機）：

   ```bash
   # 後端 API（預設 127.0.0.1:8000）
   uv run uvicorn api.main:app --reload

   # 前端開發伺服器（會將 /api 代理至 127.0.0.1:8000）
   pnpm --dir web dev
   ```

4. 單一服務啟動（前端打包由 FastAPI 提供）：

   ```bash
   pnpm --dir web build
   uv run uvicorn api.main:app --host 0.0.0.0 --port 8080
   ```

更多前端指令與開發細節見 [web/README.md](web/README.md)。

## 文件入口

| 主題       | 說明                                        | 文件                                                                                                                                                                                                                    |
| ---------- | ------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 情緒分類   | 完整分類定義、詞彙來源索引與訓練輸出對應    | [分類定義](taxonomy/taxonomy-fine.md)、[詞彙來源對照](taxonomy/taxonomy-survey.md)、[訓練分類對應](taxonomy/taxonomy-map.md#分類對應)                                                                                   |
| 標註原則   | 共用標註原則與各結構專屬規則                | [標註原則](taxonomy/annotation-rules.md)                                                                                                                                                                                |
| 語料與標註 | 語料範圍、來源總表、序列格式與 LLM 標註整合 | [語料與標註處理](data/README.md)、[文本收集範圍](data/text-collection-scope.md)、[來源總表](data/text-source-acquisition-plan.md)、[共用序列格式](data/sequence-format.md)、[標註與整合流程](data/annotation/README.md) |
| 模型訓練   | 共用合併切分與兩套任務的訓練／評估／推論    | [任務資料處理](tasks/README.md)、[短文本任務](tasks/short_text/README.md)、[長文本任務（文章／對話）](tasks/long_text/README.md)                                                                                        |
| 前端開發   | 前端指令、API 型別同步與瀏覽器端編碼說明    | [前端開發說明](web/README.md)                                                                                                                                                                                           |
| 授權與限制 | 程式碼授權與模型來源、授權限制及已知偏差    | [LICENSE](LICENSE)、[模型說明](MODEL_CARD.md)                                                                                                                                                                           |
