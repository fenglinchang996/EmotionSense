# 任務定義：文本情緒分類

## 任務範圍

EmotionSense 提供繁體中文與英文純文本的多標籤情緒分析（網站介面以繁體中文為主），支援三種輸入型態：

- **短文本**：以整則短文本為判斷單位，輸出多標籤結果。
- **長文本（文章）**：以散文、評論、心得、日記與一般文章為主，在全文語境下逐句輸出多標籤結果。
- **多輪對話**：保留說話者與發話順序，在對話語境下逐發話輸出多標籤結果。

語料格式、文類與主題規劃見[文本收集範圍](../data/text-collection-scope.md)，情緒判讀與表達者歸屬依[標註原則](../taxonomy/annotation-rules.md)。

## 分類詞彙與對應

標註階段統一使用細分類（`fine`），保留各來源原標籤供回查；訓練時再依任務需求透過版本化的分類對應檔調整輸出粒度。

| 用途 | 主責文件 |
| --- | --- |
| `fine` 標註定義與分組 | [Fine 分類定義](../taxonomy/taxonomy-fine.md) |
| 候選詞彙來源索引 | [情緒詞彙來源對照](../taxonomy/taxonomy-survey.md) |
| `go-compact`、`basic` 訓練輸出對應 | [訓練分類對應](../taxonomy/taxonomy-map.md#分類對應) |

## 模型與部署方向

三種模式共用同一套 EmbeddingGemma 2 句向量編碼器，再依任務型態交由對應分類模型預測：

- **短文本（`short_text`）**：將整筆文本的句向量送入多層感知器（MLP）分類器。
- **文章（`long_text` 的 `article` 模式）**：將全文各句向量依序排列，結合位置資訊後送入 Transformer Encoder（`baseline`）逐句分類。
- **多輪對話（`long_text` 的 `dialogue` 模式）**：將各次發話向量依序排列，結合位置資訊與說話者關係偏置（`speaker_bias`）送入 Transformer Encoder 逐發話分類。

後端（[api/main.py](../api/main.py)）啟動時載入一份 EmbeddingGemma 2，供短文本、文章與對話三個 Predictor 共用。

- 序列格式與標註資料契約：[共用序列資料格式](../data/sequence-format.md)
- LLM 標註與整合：[標註與整合流程](../data/annotation/README.md)
- 模型訓練入口：[短文本任務](../tasks/short_text/README.md)、[長文本與多輪對話任務](../tasks/long_text/README.md)

除了後端推論外，句向量架構也保留未來評估瀏覽器端推論的彈性：可考慮透過 [LiteRT-LM](https://developers.google.com/edge/litert-lm/embedding_models) 在端點執行 EmbeddingGemma 2，並將分類模型轉為 LiteRT 格式交由 [LiteRT.js](https://developers.google.com/edge/litert/web/get_started) 執行（導入前須驗證變長序列與 padding mask 處理、瀏覽器相容性及與 PyTorch 輸出的一致性）。

## 網站使用流程

基本互動流程為「**選擇短句、文章或對話 → 輸入原文 → 分析 → 查看結果**」：

1. 使用者選擇短句、文章或對話入口並輸入原文（對話入口可一併指定各則發話的說話者）。
2. 送出分析後，後端依入口呼叫對應的 Predictor：短文本回傳整筆標籤，文章與對話回傳逐句或逐發話的多標籤結果。
3. 介面於每筆文字旁顯示主要情緒標籤，點擊可展開完整標籤與分數，並可隨時修改原文重新分析。

## 標註與評估

- **資料與標註流程**：資料準備與整合流程見[資料目錄](../data/README.md#處理流程)，標註原則見[標註原則](../taxonomy/annotation-rules.md)。
- **評估指標**：評估報告涵蓋整體 Micro／Macro 指標、各類別樣本數與逐類表現，比較不同模型時應對齊相同的資料切分、分類對應與門檻。
