---
name: dataset-onboarding
description: Onboard or prepare a dataset for the short-text task through prepared/short-text.jsonl. Use when introducing a new short-text source or adapting an existing one.
---

# 資料集引入與準備規範

本技能規範短文本資料從 `raw/ -> [structured/] -> extract.py -> candidates/ -> classify_scope.py -> scope-decisions/ -> prepare.py -> prepared/short-text.jsonl` 的準備流程。各階段格式依 [`data/README.md`](../../../data/README.md)，情緒標註由[短文本情緒標註技能](../short-text-labeling/SKILL.md)處理。

## 執行流程

### 1. 來源特性與任務適配性評估

在動手寫準備程式前，先查閱 [`data/text-source-acquisition-plan.md`](../../../data/text-source-acquisition-plan.md)、[`data/text-collection-scope.md`](../../../data/text-collection-scope.md)、來源的官方或 GitHub 說明及可得的論文，評估以下項目並向使用者主動說明：

- **語域與語言**：語言（繁中、簡中、英文）、語域（臺灣當代網路語境、影劇台詞、書面語）。
- **結構契合度**：該來源是否適合短文本；例如影集簡短發話 "Yeah"、"Joey!" 可能過度依賴上下文。
- **原標籤性質**：來源自帶標籤是情緒類別、情境維度（如 Valence-Arousal）、還是對話結構。原標籤不得直接當成正式答案。
- **F／G／T 分類依據**：檢查來源欄位能否區分原本只提供一句話與從較長原文摘出一句話，以及能否支持格式、原篇文類與單筆主題分類；來源名稱或任務名稱不能直接當作逐筆分類。

### 2. 盤點檔案與參考前例

檢查 `data/sources/<dataset>/` 現況：

- `source.json`：是否有下載來源與 SHA-256。若無原始檔，使用 `uv run python -m data.common.download <dataset>` 下載。
- `raw/`：原始檔案內容是否齊全。
- `structured/`：（選用）若原始檔為 HTML、複合封裝檔，評估是否需要透過 `structure.py` 先解析出中間結構。
- `README.md`：是否已記錄檔案用途、筆數差異與使用限制。
- 文字轉換與 Id 處理可參考 [`data/sources/chinese_emobank/extract.py`](../../../data/sources/chinese_emobank/extract.py)。

用程式掃描全量資料的筆數、欄位值、缺漏與長度分布，只把摘要及分層抽樣的少量原文送入 agent 的工作脈絡。抽查數量與擴充條件依[收集範圍](../../../data/text-collection-scope.md)辦理；不讓 agent 逐筆閱讀全資料集。

### 3. 擬定方案並與使用者確認

向使用者報告評估結果，並明確確認以下事項後才動工：

1. **短文本輸出目標**：確認來源適合短文本，輸出至 `prepared/short-text.jsonl`。
2. **清洗與過濾邏輯**：哪些欄位作為內文、重複文字處理、空白與極端無意義字串排除標準。
3. **`record_id` 編碼規則**：確保全資料集唯一且可穩定回溯原始資料列（例如 `CVAS-0001`）。
4. **F／G／T 規則**：逐項展示來源欄位、抽查樣本、可批次套用的分類、模型所需的輸入與例外處理；執行前與使用者確認判定方式及具體模型，改用其他模型時也先確認。按[收集範圍](../../../data/text-collection-scope.md)先套規則，再由已確認的 Ollama 模型判斷未分類者；模型請求限制每批筆數與輸入長度，程式驗證固定輸出格式、續跑並統計結果，agent 只檢查摘要和少量分層樣本。仍未分類時報告筆數與例子，詢問使用者是否繼續使用 LLM 或人工判斷。

### 4. 依序實作與執行三階段

在來源 README 寫明三支程式的指令、清洗與 Id 規則、分類依據、指定模型及提示詞版本，並說明無法判定時如何處理。其他清整步驟若需 LLM，也記錄判斷準則、決策檔與續跑方式。之後依序執行：

- **提取**：`uv run python -m data.sources.<dataset>.extract` 產生 `candidates/short-text.jsonl`，保留文字、來源 Id 與 F／G／T 判斷所需線索。檢查文字與 Id 唯一、文字非空。
- **範圍分類**：`uv run python -m data.sources.<dataset>.classify_scope` 依規則及已確認的模型產生 `scope-decisions/short-text.jsonl`。決策按 Id 保存完整候選輸入、scope、提示詞或規則版本與實際模型。相同輸入沿用既有決定，輸入變動時停止，不重判舊資料。決策檔不提交 Git，須保留供重跑使用。
- **準備**：`uv run python -m data.sources.<dataset>.prepare` 依 Id 合併兩份檔案，驗證完整性與格式，輸出 prepared。不得在此階段重新呼叫模型。
- **準備資料契約**：輸出至 `prepared/short-text.jsonl`，包含 `text`、`source`（`dataset`, `record_id`）與 `scope`（F／G／T）；格式與未分類值依 [`data/README.md`](../../../data/README.md)。不加入情緒標籤。

### 5. 檢查準備結果

執行 `prepare.py` 後，核對來源、過濾與輸出筆數，並檢查 `prepared/short-text.jsonl` 的 `text`、`source`、`scope` 及來源切分欄位符合 [`data/README.md`](../../../data/README.md) 的格式。列出 F／G／T 各類與未分類筆數，供使用者查看準備結果。

`prepared/short-text.jsonl` 準備好後，後續還需要進行情緒標註，可以依照 [`short-text-labeling` skill](../short-text-labeling/SKILL.md) 進行。
