# 語料目錄

`data/` 負責文字語料的收集、爬取與清洗，並保存各來源的情緒標註決策。清洗後的文字輸出至各來源的 `prepared/`；情緒標註決策存於 `annotations/`，由對應任務讀取。F／G／T 收集範圍統計獨立存於 `scope/`，不進入標註與訓練管線。

## 來源目錄結構與準備規範

每個資料集位於 `data/sources/<dataset>/`，遵循以下標準結構：

```text
data/sources/<dataset>/
├── README.md               # 來源說明、欄位記錄與授權限制
├── source.json             # （按需提供）可下載原始檔的網址與 SHA-256 校驗碼
├── raw/                    # 原始檔案（保留原貌，不提交 Git）
├── structured/             # （選用）解析自 raw/ 的結構化中間檔（例如逐篇 JSON，不提交 Git）
├── extract.py              # 擷取文字與穩定 Id
├── candidates/             # 中間候選檔（不提交 Git）
│   └── short-text.jsonl
├── classify_scope.py       # （選用）獨立進行 F／G／T 統計
├── scope/                  # （選用）按 Id 保存分類結果（不提交 Git）
│   └── short-text-scope.<模型或規則>.jsonl
├── prepare.py              # 驗收候選文字並輸出標準語料
├── annotations/             # 情緒標註決策，按任務命名檔案
│   └── short-text.jsonl
└── prepared/               # （按需產生）供下游任務讀取的標準語料（不提交 Git）
    ├── short-text.jsonl    # 短文本
    ├── long-text.jsonl     # 長文本（按任務需求擴充）
    └── dialogue.jsonl      # 對話（按任務需求擴充）
```

### `structured/` 中間結構（選用）

當來源原始檔為非結構化或複合格式（如 PTT 原始 HTML、網頁爬蟲、影視劇本字幕串）時，可建立 `structure.py` 將其解析為保留完整原文結構（如發文者、時間、段落、推文串）的中間 JSON 存入 `structured/`。此目錄具備可重建性，不提交 Git。

### 短文本準備流程

語料準備的內部清洗方式容許各來源因應原始格式彈性實作；`extract.py` 擷取與中間篩選為軟性建議流程。所有短文本來源對外遵守同一項硬性契約：最終由 `prepare.py` 驗收並輸出合規的 `prepared/short-text.jsonl`。

標準建議步驟如下（指令形式為 `uv run python -m data.sources.<dataset>.<module>`）：

1. `extract.py`（建議）：從 `raw/` 或 `structured/` 產生 `candidates/short-text.jsonl`。每筆含 `text`、`source`（`dataset`、`record_id`）；來源有適用的固定切分時，也帶入 `source_split`。
2. 篩選（選用）：若推文或文本需經長度或品質篩選，可在中間執行，並在來源 README 記錄方式與決策檔。
3. `prepare.py`（必備）：輸出標準 `prepared/short-text.jsonl`，不呼叫模型。

需要獨立確認資料收集範圍（F／G／T）時，由來源獨立產出 `scope/short-text-scope.<模型或規則>.jsonl`，以穩定 Id 對應分類。每筆的 `scope` 只含 `formats`、`genres`、`topics`，不記模型名稱；模型或規則標在檔名。此檔為獨立評估語料分布之用，不提交 Git，prepared、標註與訓練流程均不讀取它。

以 `uv run python -m data.common.scope_inspect <dataset>` 統計獨立 scope 檔。加上 `--record-id <Id>` 可按 Id 對照 prepared 的原文與 scope；若有多份分類檔，以 `--scope-file <檔案>` 指定。查詢時才讀 prepared，不會寫回資料。

標註完成後，以 `uv run python -m data.common.annotation_inspect <dataset>` 自檢出廠品質（檢查欄位格式、與 prepared 原文 1-to-1 對齊、Taxonomy fine 標籤、exclusive 互斥及 family／go 映射相容性）。加上 `--record-id <Id>` 可按 Id 對照 prepared 原文與標註決策。

各階段遵守以下契約：

1. **準備結果的文字唯一**：`prepared/` 中相同文字只保留一筆，避免重複；`candidates/` 可保留重複文字的來源 Id 供回查。
2. **穩定唯一的 `record_id`**：每筆文字分配一個能回查原始資料的字串 Id（例如 `CVAS-0001`）。
3. **過濾無效內容**：剔除空白文字與不可解碼的亂碼。
4. **輸出格式**（UTF-8 JSONL，每行一個 JSON 物件）：

   - **短文本（`prepared/short-text.jsonl`）**：

     ```json
     {
       "text": "這部電影很好看",
       "source": { "dataset": "<dataset>", "record_id": "0001" }
     }
     ```

     `text` 保留原始單位的完整文字（非空白字串），不依參考長度拆句；`source.dataset` 與 `source.record_id` 為回查溯源資訊。

     `source_split` 是可選的頂層欄位。來源已有適用於本任務的固定切分時，`prepare.py` 須在每筆紀錄填入 `train`、`dev` 或 `test`，並將來源使用的 `validation` 等名稱統一為 `dev`。沒有可用切分時，整個來源都省略此欄位。來源的 `README.md` 記錄是否沿用既有切分及其切分單位。

   - **長文本與對話**：未來依各任務契約輸出至 `prepared/long-text.jsonl` 或 `prepared/dialogue.jsonl`。

可參考 [Chinese EmoBank](sources/chinese_emobank/README.md) 的來源流程。

情緒標註決策的欄位與文字修訂處理方式見[短文本任務說明](../tasks/short_text/README.md#短文本標註格式)。任務依來源 ID 連結 `prepared/` 與 `annotations/`，並以準備結果的原文及切分資訊產生訓練資料。

## 保存原則

- 原始資料存於各來源 `raw/`，保留來源原貌，不提交 Git。可由檔案網址取得的來源以 `source.json` 記錄網址與校驗碼；其他來源依其 README 記錄取得方式。
- 中間候選檔、獨立範圍分類檔與準備結果不提交 Git。情緒標註決策保存在來源的 `annotations/`，可提交 Git；其餘分類結果需要跨環境保留時須另外備份。
- 資料取得狀態與限制以[來源總表](text-source-acquisition-plan.md)為準。

個別來源的檔案安排與操作方法，見其來源目錄下的說明或程式。

## 規劃文件

- [文本收集範圍](text-collection-scope.md)：文本格式、文類、主題與保留切分原則。
- [文本資料來源總表](text-source-acquisition-plan.md)：唯一來源清單、取得狀態、適用任務與限制。
