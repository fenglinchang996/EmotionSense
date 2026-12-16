# 語料與標註處理

`data/` 負責語料取得、清洗準備與標註整合。短文本、文章與對話共用同一套[序列資料格式](sequence-format.md)，標註與整合操作見[標註與整合流程](annotation/README.md)。

## 文件分工

| 查詢內容                         | 主責文件                                      |
| -------------------------------- | --------------------------------------------- |
| 處理流程、來源目錄與保存原則     | 本文件                                        |
| 序列格式、欄位規格與標註批次結構 | [共用序列資料格式](sequence-format.md)        |
| LLM 標註、續跑與正式標註整合     | [標註與整合流程](annotation/README.md)        |
| 情緒分類定義與判讀界線           | [Fine 分類定義](../taxonomy/taxonomy-fine.md) |
| 通用標註原則                     | [標註原則](../taxonomy/annotation-rules.md)   |
| 語料範圍、F／G／T 分類與切分原則 | [文本收集範圍](text-collection-scope.md)      |
| 來源清單、取得狀態與適用任務     | [來源總表](text-source-acquisition-plan.md)   |
| 個別來源的下載、清洗、ID 與指令  | 各來源的 README                               |

## 處理流程

1. **評估來源**：查閱[來源總表](text-source-acquisition-plan.md)與官方說明，確認語言、上下文完整性、原標籤與使用條件，並定好清洗規則與 `record_id` 方案。
2. **結構化與擷取**：依來源 README 取得原始資料，用 `structure.py` 解析原始格式並輸出 `structured/`，再由 `extract.py` 執行清理、移除重複與說話者推導，輸出 `extracted.jsonl`。
3. **準備語料**：由 `prepare.py` 選取並驗證標準欄位，輸出 `prepared.jsonl`。各階段檔案的欄位規則見[序列格式](sequence-format.md#structured-與-extracted)。
4. **標註與整合**：透過 `data.annotation.annotate` 執行 LLM 批次標註，再以 `data.annotation.integrate` 整合出 `annotations.jsonl`（詳見[標註與整合流程](annotation/README.md)）。
5. **交付任務端**：由 `tasks/` 讀取各來源的 `annotations.jsonl`，進行合併、切分、統計與模型訓練。

跨來源的下載、HTTP 與語料準備工具放在 `data/common/`，LLM 標註與整合工具放在 `data/annotation/`。

## 來源目錄結構與準備規範

每個資料集放在 `data/sources/<dataset>/`，目錄結構如下：

```text
data/sources/<dataset>/
├── README.md               # 來源說明、操作方式與授權限制
├── source.json             # 下載網址與 SHA-256 校驗碼（適用時提供）
├── raw/                    # 原始檔案（保留原貌，不提交 Git）
├── structured/             # 保留完整原文結構的中間 JSONL（不提交 Git）
├── common.py               # 來源內共用路徑與設定
├── structure.py            # 原始格式解析（raw -> structured）
├── extract.py              # 來源清理、移除重複與說話者推導（structured -> extracted.jsonl）
├── prepare.py              # 選取與驗證標準欄位（extracted.jsonl -> prepared.jsonl）
├── label_mapping.json      # 來源原標籤對應至專案 taxonomy（有原標籤時提供）
├── extracted.jsonl         # 擷取結果（不提交 Git）
├── prepared.jsonl          # 標準語料（不提交 Git）
├── annotation_runs/        # LLM 標註批次紀錄（不提交 Git）
└── annotations.jsonl       # 整合後的正式標註（不提交 Git）
```

各步驟皆從專案根目錄以模組執行：

```bash
uv run python -m data.sources.<dataset>.structure
uv run python -m data.sources.<dataset>.extract
uv run python -m data.sources.<dataset>.prepare
uv run python -m data.annotation.integrate <dataset> --source-only
```

## 共用語料準備流程

已接入流程的來源（如 GoEmotions、DailyDialog、Blog-1K、EmoryNLP）皆共用 [common/processing.py](common/processing.py)。新增資料集時，只需實作原始格式解析與該來源專屬的清理規則：

| 檔案           | 來源端實作重點                                      | 可直接沿用                                                         |
| -------------- | --------------------------------------------------- | ------------------------------------------------------------------ |
| `common.py`    | 路徑常數、切分讀取順序等來源設定                    | 參考現有來源即可                                                   |
| `structure.py` | 解析原始格式、建立穩定 ID、驗證對齊並輸出中間 JSONL | [utils/jsonl.py](../utils/jsonl.py) 的 `read_jsonl`、`write_jsonl` |
| `extract.py`   | 輸入順序、`clean_record(record)` 與比對鍵            | `run_extract` 的讀檔、清理、移除重複、寫檔與統計                    |
| `prepare.py`   | 指定輸入與輸出路徑、保留模組入口                    | `run_prepare` 的 Pydantic 驗證、欄位選取、ID 唯一性檢查與統計      |
| `README.md`    | 下載方式、清理規則、ID 方案、切分順序與執行指令     | 格式與標註流程直接連結至共用文件                                   |

呼叫方式如下（`inputs` 為依保留優先序排列的 `Path` 清單）：

```python
from data.common.processing import run_extract, run_prepare, text_sequence_key

# extract.py：clean_record 回傳處理後的 record，要排除整筆時回傳 None
run_extract(inputs, extracted_path, transform=clean_record, dedupe_key=text_sequence_key)

# prepare.py：直接包裝共用流程
run_prepare(extracted_path, prepared_path)
```

- **移除重複**：`run_extract` 在清理後計算比對鍵，遇到重複時保留最早讀到的紀錄。傳入 `dedupe_key=None` 可關閉此步驟；`text_sequence_key` 會以所有 unit 的文字順序比對，需要連同說話者比對時可傳入自訂函式（參考 [EmoryNLP](sources/emorynlp/extract.py)）。
- **驗證與統計**：`run_prepare` 依 [prepared.jsonl 格式](sequence-format.md#preparedjsonl)驗證全部紀錄，全數通過才寫出檔案，失敗時回報來源路徑與行號。兩個步驟都會印出輸入、排除／重複、保留筆數與 unit 數。
- **範例參考**：短文本來源可參考 [GoEmotions](sources/goemotions/README.md)，文章可參考 [Blog-1K](sources/blog1k/README.md)，對話可參考 [DailyDialog](sources/dailydialog/README.md) 與 [EmoryNLP](sources/emorynlp/README.md)。

新增來源的測試應涵蓋原始格式解析與該來源的清理規則（可參考 [GoEmotions](sources/goemotions/test_pipeline.py) 與 [DailyDialog](sources/dailydialog/test_structure.py)）。共用流程的單元測試執行方式：

```bash
uv run python -m unittest data.common.test_processing
```

## 保存原則

- 原始資料放在各來源的 `raw/`，保留原貌、不進入版控。可直接下載的檔案以 `source.json` 記錄網址與 SHA-256，其餘取得方式記在來源 README。
- `structured/`、`extracted.jsonl`、`prepared.jsonl`、`annotation_runs/` 與 `annotations.jsonl` 均不提交 Git。要保存 LLM 標註成果時，請備份整個 `annotation_runs/<run_name>/` 目錄。
- 語料取得進度與使用限制統一記錄在[來源總表](text-source-acquisition-plan.md)。
