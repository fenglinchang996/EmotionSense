# 語料與標註處理

`data/` 負責取得語料、準備資料與整合標註。所有任務（短文本、長文本與對話）統一採用[共用序列資料格式](sequence-format.md)，標註與整合操作見[標註與整合流程](annotation/README.md)。

## 文件分工

| 查詢內容                                   | 主責文件                                      |
| ------------------------------------------ | --------------------------------------------- |
| 處理流程、來源目錄與保存原則               | 本文件                                        |
| 文章、對話與短文本序列的格式及標註批次     | [共用序列資料格式](sequence-format.md)        |
| LLM 標註、續跑與正式標註整合               | [標註與整合流程](annotation/README.md)        |
| 情緒分類定義與判讀界線                     | [Fine 分類定義](../taxonomy/taxonomy-fine.md) |
| 通用標註原則                               | [標註原則](../taxonomy/annotation-rules.md)   |
| 語料範圍、F／G／T 與切分原則               | [文本收集範圍](text-collection-scope.md)      |
| 來源清單、取得狀態與適用任務               | [來源總表](text-source-acquisition-plan.md)   |
| 個別來源的取得方式、清洗、ID 與指令        | 各來源的 README                               |

## 處理流程

1. **評估來源**：查閱來源總表、官方說明與來源 README，檢查語言、上下文完整性、原標籤和使用限制。先確認清洗規則與 `record_id` 方案，再準備資料。
2. **結構化與擷取**：依來源 README 取得原始資料，由 `structure.py` 解析原始格式並驗證來源對齊，輸出 `structured/`。已能確定序列的來源在這一步建立共用核心欄位，再由 `extract.py` 執行來源清理、去重與說話者推導，輸出 `extracted.jsonl`。
3. **準備語料**：由 `prepare.py` 選取並驗證標準欄位，輸出 `prepared.jsonl`。中間檔與最終輸出的關係見[序列格式](sequence-format.md#structured-與-extracted)。
4. **標註與整合**：依[標註與整合流程](annotation/README.md)執行 `data.annotation.annotate`（LLM 批次標註）與 `data.annotation.integrate`（依選定模式輸出 `annotations.jsonl`）。
5. **交付任務端**：由 `tasks/` 讀取各來源的 `annotations.jsonl` 進行合併、切分、統計與訓練。

`data/common/` 放跨來源的下載、連線與語料準備流程；`data/annotation/` 放共用的 LLM 標註與正式整合工具。

## 來源目錄結構與準備規範

每個資料集位於 `data/sources/<dataset>/`，遵循以下標準結構：

```text
data/sources/<dataset>/
├── README.md               # 來源說明、操作方式與授權限制
├── source.json             # 按需提供下載網址與 SHA-256 校驗碼
├── raw/                    # 原始檔案（保留原貌，不提交 Git）
├── structured/             # 保留完整原文結構的中間 JSONL（不提交 Git）
├── common.py               # 來源內共用路徑與設定
├── structure.py            # 原始格式解析工具（raw -> structured）
├── extract.py              # 來源清理、去重與說話者推導（structured -> extracted.jsonl）
├── prepare.py              # 選取與驗證標準欄位（extracted.jsonl -> prepared.jsonl）
├── label_mapping.json      # 來源原始標籤對應至專案 taxonomy（有原標籤時提供）
├── extracted.jsonl         # 擷取結果（不提交 Git）
├── prepared.jsonl          # 標準語料（不提交 Git）
├── annotation_runs/        # LLM 標註批次紀錄（不提交 Git）
└── annotations.jsonl       # 整合後的正式標註（不提交 Git）
```

各步驟皆可由專案根目錄直接以模組執行，例如：

```bash
uv run python -m data.sources.<dataset>.structure
uv run python -m data.sources.<dataset>.extract
uv run python -m data.sources.<dataset>.prepare
uv run python -m data.annotation.integrate <dataset> --source-only
```

## 共用語料準備流程

GoEmotions 與 DailyDialog 使用 [common/processing.py](common/processing.py)。新增來源若能產出[共用中間格式](sequence-format.md#structured-與-extracted)，可沿用以下分工：

| 來源端提供 | 共用流程負責 |
| --- | --- |
| `structure.py`：解析原始格式、保留穩定 ID、來源標籤與額外資訊 | JSONL 讀寫使用 [utils/jsonl.py](../utils/jsonl.py) |
| `extract.py`：有序輸入路徑、`clean_record(record)`、去重鍵 | `run_extract` 依序讀取、呼叫清理函式、去重、寫檔與統計 |
| `prepare.py`：輸入與輸出路徑 | `run_prepare` 選取標準欄位、驗證格式及來源 ID 唯一性、寫檔與統計 |

`clean_record` 回傳處理後的 record，排除整筆時回傳 `None`。來源自行決定空文字處理、序列縮減與說話者推導，不由共用流程自動套用。

`run_extract` 在清理後計算去重鍵，保留第一次遇到的紀錄及其完整標籤。`dedupe_key=None` 表示不去重；選用 `text_sequence_key` 時，以所有 unit 文字按順序組成的 tuple 比較，不比較標籤或說話者。輸入路徑順序就是跨檔案保留優先序。

```python
run_extract(inputs, extracted_path, transform=clean_record, dedupe_key=text_sequence_key)
run_prepare(extracted_path, prepared_path)
```

`run_prepare` 依[prepared 格式](sequence-format.md#preparedjsonl)檢查核心欄位，不清洗文字、不去重、不補標籤。全部紀錄通過後才寫入輸出，驗證錯誤附上輸入路徑與行號。extract 輸出輸入筆數、排除筆數、重複筆數、保留筆數與 unit 數；prepare 輸出輸入及保留筆數與 unit 數。

共用流程測試：

```bash
uv run python -m unittest data.common.test_processing
```

## 共通標註欄位

欄位所在層級與完整範例見[共用序列資料格式](sequence-format.md)。情緒判讀依[標註原則](../taxonomy/annotation-rules.md)與[分類定義](../taxonomy/taxonomy-fine.md)。

## 保存原則

- 原始資料存於各來源 `raw/`，保留來源原貌，不提交 Git。可由檔案網址取得的來源以 `source.json` 記錄網址與校驗碼；其他來源依其 README 記錄取得方式。
- `structured/`、`extracted.jsonl`、`prepared.jsonl`、`annotation_runs/` 與 `annotations.jsonl` 均不提交 Git。要保留 LLM 標註結果，請備份整個 `annotation_runs/<run_name>/` 目錄。
- 資料取得狀態與限制以[來源總表](text-source-acquisition-plan.md)為準。
