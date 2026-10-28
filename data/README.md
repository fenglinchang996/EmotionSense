# 語料目錄

`data/` 負責文字語料的收集、爬取與清洗。各來源保留自己的原始格式，清洗後的文字與收集範圍分類依適用型態輸出至各來源的 `prepared/`（例如 `short-text.jsonl`）。

## 來源目錄結構與準備規範

每個資料集位於 `data/sources/<dataset>/`，遵循以下標準結構：

```text
data/sources/<dataset>/
├── README.md               # 來源說明、欄位記錄與授權限制
├── source.json             # 原始檔案下載網址與 SHA-256 校驗碼
├── raw/                    # 原始檔案（保留原貌，不提交 Git）
├── structured/             # （選用）解析自 raw/ 的結構化中間檔（例如逐篇 JSON，不提交 Git）
├── extract.py              # 擷取文字、穩定 Id 與分類線索
├── candidates/             # 中間候選檔（不提交 Git）
│   └── short-text.jsonl
├── classify_scope.py       # 以規則及必要時的模型決定 F／G／T
├── scope-decisions/        # 按 Id 保存分類決定（不提交 Git）
│   └── short-text.jsonl
├── prepare.py              # 合併、驗收並輸出標準語料
└── prepared/               # （按需產生）供下游任務讀取的標準語料（不提交 Git）
    ├── short-text.jsonl    # 短文本
    ├── long-text.jsonl     # 長文本（按任務需求擴充）
    └── dialogue.jsonl      # 對話（按任務需求擴充）
```

### `structured/` 中間結構（選用）

當來源原始檔為非結構化或複合格式（如 PTT 原始 HTML、網頁爬蟲、影視劇本字幕串）時，可建立 `structure.py` 將其解析為保留完整原文結構（如發文者、時間、段落、推文串）的中間 JSON 存入 `structured/`。此目錄具備可重建性，不提交 Git。

### 短文本準備流程

每個要產出短文本 prepared 的來源，依序執行 `extract.py`、`classify_scope.py`、`prepare.py`，指令形式為 `uv run python -m data.sources.<dataset>.<module>`。來源的 README 記錄實際指令、清洗與 Id 規則、F／G／T 的規則依據、模型與提示詞版本，以及無法判定時的處理方式。若其他清整步驟也需 LLM 判斷，來源 README 同樣記錄判斷準則、模型、提示詞版本、決策檔與續跑方式。

1. `extract.py` 從 `raw/` 或 `structured/` 產生 `candidates/short-text.jsonl`。每筆含 `text`、`source`（`dataset`、`record_id`）及來源專用的 `scope_input` 物件，保留分類所需的原始線索。來源有適用的固定切分時，也帶入 `source_split`。
2. `classify_scope.py` 讀取 candidates，依已確認的規則與必要時的模型產生 `scope-decisions/short-text.jsonl`。每筆保存 `record_id`、完整的候選 `input`、最後採用的 `scope`、`prompt_version`（純規則來源記規則版本）與實際 `model`（純規則為 `null`）。既有 Id 且輸入相同時跳過；同 Id 的文字或來源線索變動時停止，交由人確認。新增 Id 才追加分類。改變規則或提示詞也不自動重判舊 Id。決策檔含原文且不提交 Git，重新執行前須保留或備份。
3. `prepare.py` 只讀取 candidates 與決策檔，依 Id 合併並驗收，再輸出 `prepared/short-text.jsonl`。它不重新解析 raw，也不呼叫模型。

三階段遵守以下契約：

1. **單一文字唯一**：相同文字只保留一筆，避免重複。
2. **穩定唯一的 `record_id`**：每筆文字分配一個能回查原始資料的字串 Id（例如 `CVAS-0001`）。
3. **過濾無效內容**：剔除空白文字與不可解碼的亂碼。
4. **可重現的分類**：依[收集範圍](text-collection-scope.md)判定 F／G／T。來源或子集規則寫入 `classify_scope.py`。若程式規則無法判定，依來源 README 記錄的決議使用指定模型，無足夠依據的軸保留未分類。
5. **輸出格式**（UTF-8 JSONL，每行一個 JSON 物件）：

   - **短文本（`prepared/short-text.jsonl`）**：

     ```json
     {
       "text": "這部電影很好看",
       "source": { "dataset": "<dataset>", "record_id": "0001" },
       "scope": {
         "formats": ["F02"],
         "genres": ["G02"],
         "topics": ["T08"],
         "classified_by": { "formats": "rule", "genres": "ollama:<model>", "topics": "ollama:<model>" }
       }
     }
     ```

     `text` 保留原始單位的完整文字（非空白字串），不依參考長度拆句；`source.dataset` 與 `source.record_id` 為回查溯源資訊。

     `source_split` 是可選的頂層欄位。來源已有適用於本任務的固定切分時，`prepare.py` 須在每筆紀錄填入 `train`、`dev` 或 `test`，並將來源使用的 `validation` 等名稱統一為 `dev`。沒有可用切分時，整個來源都省略此欄位。來源的 `README.md` 記錄是否沿用既有切分及其切分單位。

     `scope.formats` 是不重複的 F 代碼陣列，可複選；`scope.genres` 是不重複的 G 代碼陣列；`scope.topics` 是不重複的 T 代碼陣列，第一個為主要主題。無法判定時用空陣列。`scope.classified_by` 分別記錄三軸最後採用的判定者：規則為 `rule`，模型為 `ollama:<model>`、`codex:<model>` 或 `gemini:<model>`，其中 `<model>` 是實際模型名稱；未分類為 `null`。同一軸若經模型補充或修正，以最後採用的判定者為準。`scope` 不送進情緒標註模型，但會原樣保留到標註與切分檔。短文本的 `prepared`、標註與切分檔皆須包含 `scope`。

   - **長文本與對話**：未來依各任務契約輸出至 `prepared/long-text.jsonl` 或 `prepared/dialogue.jsonl`。

可參考 [Chinese EmoBank](sources/chinese_emobank/README.md) 的完整三階段流程。

## 保存原則

- 原始資料存於各來源 `raw/`，保留來源原貌，不提交 Git；來源網址與校驗碼記錄於 `source.json`，讓資料可追溯或重新取得。
- 中間候選檔、分類決策檔與準備結果不提交 Git。分類決策檔含模型已判斷的結果，跨環境重跑前須另外備份。
- 資料取得狀態與限制以[來源總表](text-source-acquisition-plan.md)為準。

個別來源的檔案安排與操作方法，見其來源目錄下的說明或程式。

## 規劃文件

- [文本收集範圍](text-collection-scope.md)：文本格式、文類、主題與保留切分原則。
- [文本資料來源總表](text-source-acquisition-plan.md)：唯一來源清單、取得狀態、適用任務與限制。
