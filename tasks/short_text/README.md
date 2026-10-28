# 短文本情緒分類任務 (`tasks/short_text`)

本目錄負責短文本情緒多標籤分類任務，涵蓋資料標註、合併檢查、資料集切分與模型訓練。

## 依賴關係

- **語料輸入**：讀取 `data/sources/<dataset>/prepared/short-text.jsonl`。
- **分類定義**：讀取 `taxonomy/taxonomy-fine.jsonl`，並透過映射檔（如 `taxonomy/mapping-fine-to-family-v1.json` 或 `taxonomy/mapping-fine-to-go-v1.json`）進行訓練收攏。

## 目錄結構

```text
tasks/short_text/
├── README.md               # 任務說明、標註格式與操作指令（本檔）
├── annotations/
│   ├── short-text.<dataset>.jsonl # 各來源的標註結果
│   ├── short-text.full.jsonl      # 合併後的完整標註
│   └── splits/
│       ├── short-text.train.jsonl # 固定的訓練集
│       ├── short-text.dev.jsonl   # 固定的驗證集
│       └── short-text.test.jsonl  # 固定的測試集
├── annotate_ollama.py      # Ollama 批次標註工具
├── merge.py                # 合併各來源標註至 short-text.full.jsonl
├── inspect.py              # 驗證標註格式、標籤與分類映射
├── split.py                # 切分 train / dev / test
├── stats.py                # 統計指定標註檔或切分檔
├── train.py                # 訓練多標籤分類模型
└── predict.py              # 互動與單句推論 CLI
```

## 短文本標註格式

短文本以一筆原文為單位，使用 UTF-8 JSONL（每行一個 JSON 物件）。

### 1. 輸入格式（來自 `data/sources/<dataset>/prepared/short-text.jsonl`）

```json
{
  "text": "這部電影很好看",
  "source": { "dataset": "example_dataset", "record_id": "0001" },
  "scope": {
    "formats": ["F02"],
    "genres": ["G02"],
    "topics": ["T08"],
    "classified_by": { "formats": "rule", "genres": "ollama:gemma4:26b-mlx", "topics": "ollama:gemma4:26b-mlx" }
  }
}
```

`scope` 記錄[語料收集範圍](../../data/text-collection-scope.md)，欄位格式見 [`data/README.md`](../../data/README.md)。情緒標註模型只依 `text` 判斷；`source` 用來對回紀錄，`scope` 不傳給模型。標註檔、合併檔與切分檔原樣保留 `scope`，也保留來源提供的 `source_split`。

### 2. 標註輸出格式（寫入 `tasks/short_text/annotations/short-text.<dataset>.jsonl`）

```json
{
  "text": "這部電影很好看",
  "source": { "dataset": "example_dataset", "record_id": "0001" },
  "scope": {
    "formats": ["F02"],
    "genres": ["G02"],
    "topics": ["T08"],
    "classified_by": { "formats": "rule", "genres": "ollama:gemma4:26b-mlx", "topics": "ollama:gemma4:26b-mlx" }
  },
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
| `text`、`source`、`scope` | 與來源準備紀錄完全一致；`scope` 不用於情緒判斷。 |
| `source_split` | 來源有可用切分時原樣保留，欄位規則見 [`data/README.md`](../../data/README.md)。 |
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
  --model <model-name>

# 2. 合併各來源標註至 annotations/short-text.full.jsonl
uv run python -m tasks.short_text.merge

# 3. 驗證標註格式與映射
uv run python -m tasks.short_text.inspect --mapping family
uv run python -m tasks.short_text.inspect --mapping go

# 4. 驗證並產生固定的 train / dev / test 檔案
uv run python -m tasks.short_text.split

# 5. 查看最終切分的標籤與 scope 統計
uv run python -m tasks.short_text.stats \
  short-text.train.jsonl short-text.dev.jsonl short-text.test.jsonl \
  --mapping family

# 也可只查看合併檔或單一來源標註檔
uv run python -m tasks.short_text.stats short-text.full.jsonl

# 6. 訓練多標籤分類模型
uv run python -m tasks.short_text.train --mapping family

# 7. 單句或互動式情緒預測
uv run python -m tasks.short_text.predict --text "這部電影很好看！" --mapping family
uv run python -m tasks.short_text.predict --mapping family  # 互動模式
```

`stats.py` 接受 `annotations/` 或 `annotations/splits/` 內的檔名，不需輸入路徑。輸入兩個以上檔案時，各檔筆數占比以所有輸入檔案的筆數總和為分母。一般 label 與 scope 占比以各檔總筆數為分母；映射後的 label 占比以可映射筆數為分母。多標籤資料的各項占比可合計超過 100%。

`split.py` 優先沿用 `source_split`。來源只有 train/test 時，若原 train 至少有兩筆，便依固定雜湊順序取約一成作 dev，原 test 保持不變。沒有 `source_split` 的來源則依來源 ID 固定切為 8:1:1。`source_split` 記錄來源原切分，最後的資料集切分由輸出檔名表示。自動分出的 dev 以單筆紀錄為單位；同作者、作品或討論串的來源須先依[切分互斥原則](../../data/text-collection-scope.md#原文保留與切分原則)確認適用性。

`train.py` 只讀三個切分檔，不會重新切分。來源標註變動後，依序重跑 `merge.py`、`split.py`、`train.py`。訓練時比較檔案修改時間：哪個切分檔變動就重算哪個向量；訓練集變動則重訓分類頭；映射變動則全部重算並重訓。`--force` 會重算全部向量並重訓。
