---
name: dataset-onboarding
description: Onboard, prepare, or adapt a dataset for downstream emotion classification tasks (short-text, long-text, dialogue). Use whenever a new dataset is introduced or prepared for training/annotation.
---

# 資料集引入與準備規範

本技能規範新資料集引入專案，或將既有語料準備為特定任務（短文本、長文本、多輪對話）輸入的標準管道。嚴格遵循 `raw/ -> [structured/] -> prepare.py -> prepared/ -> tasks/` 分層架構，禁止跳過管道硬幹或手造資料。

## 執行流程

### 1. 來源特性與任務適配性評估

在動手寫準備程式前，先查閱 [`data/text-source-acquisition-plan.md`](../../../data/text-source-acquisition-plan.md)、[`data/text-collection-scope.md`](../../../data/text-collection-scope.md)、來源的官方或 GitHub 說明及可得的論文，評估以下項目並向使用者主動說明：

- **語域與語言**：語言（繁中、簡中、英文）、語域（臺灣當代網路語境、影劇台詞、書面語）。
- **結構契合度**：目標若是短文本，該來源是否過度依賴上下文（如影集簡短發話 "Yeah"、"Joey!" 可能缺乏足夠語境）；目標若是長文本或對話，是否具備完整的篇章邊界或發話順序。
- **原標籤性質**：來源自帶標籤是情緒類別、情境維度（如 Valence-Arousal）、還是對話結構。原標籤不得直接當成正式答案。
- **F／G／T 分類依據**：檢查來源欄位能否區分原本只提供一句話與從較長原文摘出一句話，以及能否支持格式、原篇文類與單筆主題分類；來源名稱或任務名稱不能直接當作逐筆分類。

### 2. 盤點檔案與參考前例

檢查 `data/sources/<dataset>/` 現況：

- `source.json`：是否有下載來源與 SHA-256。若無原始檔，使用 `uv run python -m data.common.download <dataset>` 下載。
- `raw/`：原始檔案內容是否齊全。
- `structured/`：（選用）若原始檔為 HTML、複合封裝檔，評估是否需要透過 `structure.py` 先解析出中間結構。
- `README.md`：是否已記錄檔案用途、筆數差異與使用限制。
- 文字轉換與 Id 處理可參考 [`data/sources/chinese_emobank/prepare.py`](../../../data/sources/chinese_emobank/prepare.py)。

用程式掃描全量資料的筆數、欄位值、缺漏與長度分布，只把摘要及分層抽樣的少量原文送入 agent 的工作脈絡。抽查數量與擴充條件依[收集範圍](../../../data/text-collection-scope.md)辦理；不讓 agent 逐筆閱讀全資料集。

### 3. 擬定方案並與使用者確認

向使用者報告評估結果，並明確確認以下事項後才動工：

1. **支援任務與輸出目標**：確認要產出哪種標準語料（`prepared/short-text.jsonl`、`long-text.jsonl` 或 `dialogue.jsonl`）。
2. **清洗與過濾邏輯**：哪些欄位作為內文、重複文字處理、空白與極端無意義字串排除標準。
3. **`record_id` 編碼規則**：確保全資料集唯一且可穩定回溯原始資料列（例如 `CVAS-0001`、`MELD-train-0001`）。
4. **F／G／T 規則**：逐項展示來源欄位、抽查樣本、可批次套用的分類、模型所需的輸入與例外處理；執行前與使用者確認判定方式及具體模型，改用其他模型時也先確認。按[收集範圍](../../../data/text-collection-scope.md)先套規則，再由已確認的 Ollama 模型判斷未分類者；模型請求限制每批筆數與輸入長度，程式驗證固定輸出格式、續跑並統計結果，agent 只檢查摘要和少量分層樣本。仍未分類時報告筆數與例子，詢問使用者是否繼續請 Codex 或 Gemini 判斷。
5. **下游情緒標籤策略**：任務端要如何取得標籤（透過 Ollama 或 LLM 重新標註，或是撰寫舊標籤映射規則）。

### 4. 撰寫 `prepare.py` 並自動產出

編寫 `data/sources/<dataset>/prepare.py`，遵守以下契約：

- **統一執行指令**：`uv run python -m data.sources.<dataset>.prepare`。
- **支援多任務慣例**：若單一資料集同時支援多個任務（如 PTT 同時有短文本推文與長文章），透過 `--task` 參數區分（如 `--task short-text`、`--task long-text`，預設為主要任務或全產出）。
- **準備資料契約**：短文本來源輸出至 `prepared/short-text.jsonl`，包含 `text`、`source`（`dataset`, `record_id`）與 `scope`（F／G／T）；格式與未分類值依 [`data/README.md`](../../../data/README.md)。長文本與對話先確認任務格式，並保留 F／G／T。`prepared/` 不含情緒標籤。
- **分類重現**：確定性的來源或子集規則由程式實作；需要逐筆判斷時，先保存以穩定 Id 對應的決定，再由 `prepare.py` 讀取。每次執行不得重新呼叫模型猜分類。
- **品質檢核**：腳本內必須檢查「單一文字唯一」、「`record_id` 唯一且無缺漏」、「無空白文字」。

### 5. 銜接下游任務

語料產出完成後，引導使用者進入對應的 `tasks/<task>/` 管道：

1. 標註／映射：短文本產生 `tasks/short_text/annotations/short-text.<dataset>.jsonl`；其他任務依各自的格式規範。
   情緒模型只依文字判斷；標註輸出原樣保留 `prepared/` 的 `scope`。
2. 合併與檢驗：`uv run python -m tasks.<task>.merge` 與 `inspect`。
3. 切分與訓練：`uv run python -m tasks.<task>.split` 與 `train`。
