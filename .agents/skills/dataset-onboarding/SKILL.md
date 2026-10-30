---
name: dataset-onboarding
description: Onboard or prepare a dataset for the short-text task through short_text/prepared.jsonl. Use when introducing a new short-text source or adapting an existing one.
---

# 資料集引入與準備規範

本技能規範短文本資料從 `raw/ -> [structured/] -> short_text/extract.py -> short_text/candidates.jsonl -> short_text/prepare.py -> short_text/prepared.jsonl` 的準備流程。F／G／T 分布評估是來源層的可選獨立工作。各階段格式依 [`data/README.md`](../../../data/README.md)，情緒標註由[短文本情緒標註技能](../short-text-labeling/SKILL.md)處理。

## 執行流程

### 1. 來源特性與任務適配性評估

在動手寫準備程式前，先查閱 [`data/text-source-acquisition-plan.md`](../../../data/text-source-acquisition-plan.md)、來源的官方或 GitHub 說明及可得的論文，評估以下項目並向使用者主動說明：

- **語域與語言**：語言（繁中、簡中、英文）、語域（臺灣當代網路語境、影劇台詞、書面語）。
- **結構契合度**：該來源是否適合短文本；例如影集簡短發話 "Yeah"、"Joey!" 可能過度依賴上下文。
- **原標籤性質**：來源自帶標籤是情緒類別、情境維度（如 Valence-Arousal）、還是對話結構。原標籤不得直接當成正式答案。

### 2. 盤點檔案與參考前例

檢查 `data/sources/<dataset>/` 現況：

- `source.json`：是否有下載來源與 SHA-256。若無原始檔，使用 `uv run python -m data.common.download <dataset>` 下載。
- `raw/`：原始檔案內容是否齊全。
- `structured/`：（選用）若原始檔為 HTML、複合封裝檔，評估是否需要透過 `structure.py` 先解析出中間結構。
- `README.md`：是否已記錄檔案用途、筆數差異與使用限制。
- 文字轉換與 Id 處理可參考 [`data/sources/chinese_emobank/short_text/extract.py`](../../../data/sources/chinese_emobank/short_text/extract.py)。

用程式掃描全量資料的筆數、欄位值、缺漏與長度分布，只把摘要及分層抽樣的少量原文送入 agent 的工作脈絡，不讓 agent 逐筆閱讀全資料集。

### 3. 擬定方案並與使用者確認

向使用者報告評估結果，並明確確認以下事項後才動工：

1. **短文本輸出目標**：確認來源適合短文本，輸出至 `short_text/prepared.jsonl`。
2. **清洗與過濾邏輯**：哪些欄位作為內文、重複文字處理、空白與極端無意義字串排除標準。
3. **`record_id` 編碼規則**：確保全資料集唯一且可穩定回溯原始資料列（例如 `CVAS-0001`）。

### 4. 依序實作與執行

在來源 README 寫明實際指令、清洗與 Id 規則。清洗與提取方式依資料特性彈性安排（`short_text/extract.py` 與篩選為軟性建議實作）：

- **提取與篩選（建議）**：若原始資料為非結構化、多檔案或含有雜訊推文，可實作 `short_text/extract.py` 產生 `short_text/candidates.jsonl`，必要時加入篩選步驟。
- **準備（必備）**：`uv run python -m data.sources.<dataset>.prepare --task short_text` 驗證完整性與格式後輸出 prepared。
- **準備資料契約（硬性）**：輸出至 `short_text/prepared.jsonl`，包含 `text`、`source`（`dataset`, `record_id`）及適用時的 `source_split`；格式依 [`data/README.md`](../../../data/README.md)。不加入情緒標籤或 F／G／T。

若另做收集範圍評估，先依[收集範圍](../../../data/text-collection-scope.md)與使用者確認規則及具體模型，獨立產出 `short_text/scope/short-text-scope.<模型或規則>.jsonl`。模型輸入要分批並可續跑，結果按 Id 保存；此獨立步驟不影響 prepared 或情緒標註。

### 5. 檢查準備結果

執行 `short_text/prepare.py` 後，核對來源、過濾與輸出筆數，並檢查 `short_text/prepared.jsonl` 的 `text`、`source` 及來源切分欄位符合 [`data/README.md`](../../../data/README.md) 的格式。

`short_text/prepared.jsonl` 準備好後，後續還需要進行情緒標註，可以依照 [`short-text-labeling` skill](../short-text-labeling/SKILL.md) 進行。
