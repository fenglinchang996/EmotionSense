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
2. **結構化與擷取**：依來源 README 取得原始資料，由 `structure.py` 解析為保留原貌的 `structured/`，再由 `extract.py` 完成清理、去重並設定 `kind`（`short_text`、`dialogue` 或 `article`）與 `units`，輸出 `extracted.jsonl`。
3. **準備語料**：由 `prepare.py` 將來源原始標籤放入 `units[].original_labels`，輸出標準 `prepared.jsonl`。
4. **標註與整合**：依[標註與整合流程](annotation/README.md)執行 `data.annotation.annotate`（LLM 批次標註）與 `data.annotation.integrate`（結合 `label_mapping.json` 輸出 `annotations.jsonl`）。
5. **交付任務端**：由 `tasks/` 讀取各來源的 `annotations.jsonl` 進行合併、切分、統計與訓練。

`data/common/` 放跨來源的下載與連線工具；`data/annotation/` 放共用的 LLM 標註與正式整合工具。

## 來源目錄結構與準備規範

每個資料集位於 `data/sources/<dataset>/`，遵循以下標準結構：

```text
data/sources/<dataset>/
├── README.md               # 來源說明、操作方式與授權限制
├── source.json             # 按需提供下載網址與 SHA-256 校驗碼
├── raw/                    # 原始檔案（保留原貌，不提交 Git）
├── structured/             # 保留完整原文結構的中間 JSONL（不提交 Git）
├── common.py               # 來源內共用路徑與 JSONL 讀寫工具
├── structure.py            # 原始格式解析工具（raw -> structured）
├── extract.py              # 清理、去重、決定 kind 與 units（structured -> extracted.jsonl）
├── prepare.py              # 轉出標準 original_labels（extracted.jsonl -> prepared.jsonl）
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

## 共通標註欄位

欄位所在層級與完整範例見[共用序列資料格式](sequence-format.md)。情緒判讀依[標註原則](../taxonomy/annotation-rules.md)與[分類定義](../taxonomy/taxonomy-fine.md)。

| 欄位               | 規則                                                                                                                               |
| ------------------ | ---------------------------------------------------------------------------------------------------------------------------------- |
| `labels`           | 非空、無重複的分類 ID 陣列，依指定分類版本的定義及互斥規則選標。                                                                   |
| `taxonomy_version` | 標註使用的分類識別名稱，如 `fine`。                                                                                                |
| `verified`         | 布林值。依本專案分類標準覆核並認可整組標籤後才設為 `true`。官方標籤與 LLM 標註整合時均為 `false`。                                 |
| `llm_evidence`     | LLM 對該 unit 的判斷依據，指出已選標籤對應的原文與原因，或判為 `neutral`／`unknown` 的原因。                                       |
| `labeler`          | 標籤產生者，含 `kind`（`llm` 或 `human`）、`model` 與 `reasoning`。                                                                |
| `recorded_at`      | 候選批次保存的 UTC 時間。                                                                                                          |

## 保存原則

- 原始資料存於各來源 `raw/`，保留來源原貌，不提交 Git。可由檔案網址取得的來源以 `source.json` 記錄網址與校驗碼；其他來源依其 README 記錄取得方式。
- `structured/`、`extracted.jsonl`、`prepared.jsonl`、`annotation_runs/` 與 `annotations.jsonl` 均不提交 Git。要保留 LLM 標註結果，請備份整個 `annotation_runs/<run_name>/` 目錄。
- 資料取得狀態與限制以[來源總表](text-source-acquisition-plan.md)為準。
