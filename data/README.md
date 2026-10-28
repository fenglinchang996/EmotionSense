# 語料目錄

`data/` 負責文字語料的收集、爬取與清洗。各來源保留自己的原始格式，清洗後的文字輸出至各來源的 `prepared/`。F／G／T 收集範圍統計獨立存於 `scope/`，不進入標註與訓練管線。

## 來源目錄結構與準備規範

每個資料集位於 `data/sources/<dataset>/`，遵循以下標準結構：

```text
data/sources/<dataset>/
├── README.md               # 來源說明、欄位記錄與授權限制
├── source.json             # 原始檔案下載網址與 SHA-256 校驗碼
├── raw/                    # 原始檔案（保留原貌，不提交 Git）
├── structured/             # （選用）解析自 raw/ 的結構化中間檔（例如逐篇 JSON，不提交 Git）
├── extract.py              # 擷取文字與穩定 Id
├── candidates/             # 中間候選檔（不提交 Git）
│   └── short-text.jsonl
├── classify_scope.py       # （選用）獨立進行 F／G／T 統計
├── scope/                  # （選用）按 Id 保存分類結果（不提交 Git）
│   └── short-text-scope.<模型或規則>.jsonl
├── prepare.py              # 驗收候選文字並輸出標準語料
└── prepared/               # （按需產生）供下游任務讀取的標準語料（不提交 Git）
    ├── short-text.jsonl    # 短文本
    ├── long-text.jsonl     # 長文本（按任務需求擴充）
    └── dialogue.jsonl      # 對話（按任務需求擴充）
```

### `structured/` 中間結構（選用）

當來源原始檔為非結構化或複合格式（如 PTT 原始 HTML、網頁爬蟲、影視劇本字幕串）時，可建立 `structure.py` 將其解析為保留完整原文結構（如發文者、時間、段落、推文串）的中間 JSON 存入 `structured/`。此目錄具備可重建性，不提交 Git。

### 短文本準備流程

每個要產出短文本 prepared 的來源先執行 `extract.py`，再執行 `prepare.py`。指令形式為 `uv run python -m data.sources.<dataset>.<module>`。來源的 README 記錄實際指令、清洗與 Id 規則。若來源另需候選篩選，可在擷取後、準備前執行，並在 README 記錄續跑方式。

1. `extract.py` 從 `raw/` 或 `structured/` 產生 `candidates/short-text.jsonl`。每筆含 `text`、`source`（`dataset`、`record_id`）；來源有適用的固定切分時，也帶入 `source_split`。
2. `prepare.py` 讀取 candidates，驗收後輸出 `prepared/short-text.jsonl`，不重新解析 raw，也不呼叫模型。

需要評估 F／G／T 分布時，由來源獨立產出 `scope/short-text-scope.<模型或規則>.jsonl`，以穩定 Id 對應分類。每筆的 `scope` 只含 `formats`、`genres`、`topics`，不記模型名稱；模型或規則標在檔名。分類方式與續跑規則記錄在來源 README。此檔不提交 Git，含原文時須自行備份；prepared、標註與訓練流程均不讀取它。

以 `uv run python -m data.common.scope_inspect <dataset>` 統計獨立 scope 檔。加上 `--record-id <Id>` 可按 Id 對照 prepared 的原文與 scope；若有多份分類檔，以 `--scope-file <檔案>` 指定。查詢時才讀 prepared，不會寫回資料。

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

## 保存原則

- 原始資料存於各來源 `raw/`，保留來源原貌，不提交 Git；來源網址與校驗碼記錄於 `source.json`，讓資料可追溯或重新取得。
- 中間候選檔、獨立範圍分類檔與準備結果不提交 Git。需要保留分類結果時，跨環境重跑前須另外備份。
- 資料取得狀態與限制以[來源總表](text-source-acquisition-plan.md)為準。

個別來源的檔案安排與操作方法，見其來源目錄下的說明或程式。

## 規劃文件

- [文本收集範圍](text-collection-scope.md)：文本格式、文類、主題與保留切分原則。
- [文本資料來源總表](text-source-acquisition-plan.md)：唯一來源清單、取得狀態、適用任務與限制。
