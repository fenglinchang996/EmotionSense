# 短文本情緒分類任務 (`tasks/short_text`)

本目錄負責短文本情緒多標籤分類任務，涵蓋資料標註、合併檢查、資料集切分與模型訓練。

## 依賴關係

- **語料輸入**：讀取 `data/sources/<dataset>/prepared/short-text.jsonl`。
- **分類定義**：讀取 `taxonomy/taxonomy-fine.jsonl`，並透過映射檔（如 `taxonomy/mapping-fine-to-family-v1.json` 或 `taxonomy/mapping-fine-to-go-v1.json`）進行訓練收攏。

## 目錄結構

```text
tasks/short_text/
├── README.md               # 任務說明、標註格式與操作指令（本檔）
├── annotations/<dataset>.jsonl # 各資料集的標註結果
├── dataset.jsonl           # 合併後的總標註檔（供切分與訓練使用）
├── annotate_ollama.py      # Ollama 批次標註工具
├── merge.py                # 合併各來源標註至 dataset.jsonl
├── inspect.py              # 檢查標註格式、標籤統計與分類映射覆蓋率
├── split.py                # 切分 train / dev / test
└── train.py                # 訓練多標籤分類模型
```

## 短文本標註格式

短文本以一筆原文為單位，使用 UTF-8 JSONL（每行一個 JSON 物件）。

### 1. 輸入格式（來自 `data/sources/<dataset>/prepared/short-text.jsonl`）

```json
{
  "text": "這部電影很好看",
  "source": { "dataset": "example_dataset", "record_id": "0001" }
}
```

### 2. 標註輸出格式（寫入 `tasks/short_text/annotations/<dataset>.jsonl`）

```json
{
  "text": "這部電影很好看",
  "source": { "dataset": "example_dataset", "record_id": "0001" },
  "labels": ["approval"],
  "taxonomy_version": "fine",
  "verified": false,
  "evidence": "「很好看」是說話者對電影的肯定評價。",
  "labeler": {
    "kind": "llm",
    "model": "example-model",
    "reasoning": "think=false"
  }
}
```

| 欄位 | 規則 |
| --- | --- |
| `text`、`source` | 與來源準備紀錄完全一致。 |
| `labels` | 非空、無重複的分類 `id` 陣列，依 `taxonomy_version` 定義判斷。`neutral` 與 `unknown` 必須各自單獨使用。 |
| `taxonomy_version` | 標註使用的分類識別名稱（如 `"fine"`）。 |
| `verified` | 人工檢查並認可整組標籤後設為 `true`；LLM 標註一律為 `false`。 |
| `evidence` | LLM 標註時必填（人工標註可選），直接指出各個已選標籤對應的原文片段與原因（或判為 `neutral`／`unknown` 的原因），不寫未選標籤的排除過程。人工改標時須同步修正或移除此欄。 |
| `labeler` | 標註者資訊：`kind`（`"llm"` 或 `"human"`）、`model`（模型名稱或 `null`）、`reasoning`（思考設定或 `null`）。 |

## 常用指令

```bash
# 1. 使用 Ollama 批次標註指定資料集
uv run python -m tasks.short_text.annotate_ollama \
  data/sources/<dataset>/prepared/short-text.jsonl \
  tasks/short_text/annotations/<dataset>.jsonl \
  --model <model-name>

# 2. 合併各來源標註至 dataset.jsonl
uv run python -m tasks.short_text.merge

# 3. 檢查標註格式、標籤統計與映射覆蓋率
uv run python -m tasks.short_text.inspect --mapping family
uv run python -m tasks.short_text.inspect --mapping go

# 4. 產生穩定的 train / dev / test 切分統計
uv run python -m tasks.short_text.split

# 5. 訓練多標籤分類模型
uv run python -m tasks.short_text.train
```
