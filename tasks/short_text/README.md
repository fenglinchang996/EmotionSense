# 短文本情緒分類任務 (`tasks/short_text`)

本目錄負責短文本情緒多標籤分類任務，涵蓋資料合併檢查、切分與模型訓練。各來源的標註決策保存在 `data/sources/<dataset>/annotations/short-text.jsonl`。

## 依賴關係

- **語料與決策輸入**：讀取 `data/sources/<dataset>/prepared/short-text.jsonl` 與同來源的 `annotations/short-text.jsonl`。
- **分類定義**：讀取 `taxonomy/taxonomy-fine.jsonl`，並透過映射檔（如 `taxonomy/mapping-fine-to-family-v1.json` 或 `taxonomy/mapping-fine-to-go-v1.json`）進行訓練收攏。

## 目錄結構

```text
tasks/short_text/
├── README.md               # 任務說明、標註格式與操作指令（本檔）
├── common.py               # 任務路徑常數與分類映射載入
├── annotations/             # 從來源 prepared 與標註決策產生的任務資料（受 Git 忽略）
│   ├── short-text.full.jsonl # 合併後的完整標註
│   └── splits/
│       ├── short-text.train.jsonl # 固定的訓練集
│       ├── short-text.dev.jsonl   # 固定的驗證集
│       └── short-text.test.jsonl  # 固定的測試集
├── merge.py                # 一站式驗收並合併各來源標註至 short-text.full.jsonl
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
  "source": { "dataset": "example_dataset", "record_id": "0001" }
}
```

情緒標註模型只依 `text` 判斷；`source` 用來對回紀錄。合併檔與切分檔保留 prepared 提供的 `source_split`。

### 2. 標註決策格式（寫入 `data/sources/<dataset>/annotations/short-text.jsonl`）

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
| `text`、`source` | 保存標註時的原文與來源 ID，用於發現同 ID 的文字修訂。 |
| `source_split` | 不寫入決策檔；合併時從最新 prepared 取得，欄位規則見 [`data/README.md`](../../data/README.md)。 |
| `labels` | 非空、無重複的分類 `id` 陣列，依 `taxonomy_version` 定義判斷。`neutral` 與 `unknown` 必須各自單獨使用。 |
| `taxonomy_version` | 標註使用的分類識別名稱（如 `"fine"`）。 |
| `verified` | 人工檢查並認可整組標籤後設為 `true`；尚未經人工認可的 LLM 標註為 `false`。 |
| `evidence` | LLM 標註時必填（人工標註可選），直接指出各個已選標籤對應的原文片段與原因（或判為 `neutral`／`unknown` 的原因），不寫未選標籤的排除過程。人工改標時須同步修正或移除此欄。 |
| `labeler` | 標籤產生者資訊：`kind`（`"llm"` 或 `"human"`）、`model`（模型名稱或 `null`）、`reasoning`（思考設定或 `null`）。人工僅認可 LLM 標籤時仍保留 `llm`；人工自行標註或改標籤時才改為 `human`。 |

`source.dataset + source.record_id + taxonomy_version` 用來尋找決策。同一 ID 的文字變動時，不自動沿用原標籤：先比較舊文與新文，再逐筆決定沿用、重標或暫不納入。沿用須提供對新文有效的 `evidence`；重標與沿用會追加新紀錄，保留舊文的決策。若文字改回舊版，也須明確選擇；沿用時會取該舊版保存的標籤。未改動的舊決策可直接重用，不因本次使用不同模型而重新標註。

`merge.py` 以本次 prepared 的紀錄為準，只輸出目前對得上文字的決策；來源已移除的 ID 留在決策檔，不進入合併檔。合併時由 [`data.common.annotation_inspect`](../../data/common/annotation_inspect.py) 自動強制全檢格式、Taxonomy 標籤、文字一致性與映射相容性；缺少決策或文字變更未處理時，預設停止合併；明確指定 `--skip-unresolved` 才暫時排除這些紀錄。`verified: true` 的人工確認紀錄不會被批次標註自動覆蓋。各來源標註完成後的獨立出廠驗收，使用 `uv run python -m data.common.annotation_inspect <dataset>`。

## 常用指令

```bash
# 1. 一站式驗收並合併各來源標註至 annotations/short-text.full.jsonl
uv run python -m tasks.short_text.merge
# 使用者決定暫不納入尚未標註或文字已變動的紀錄時，才加上 --skip-unresolved

# 2. 驗證並產生固定的 train / dev / test 檔案
uv run python -m tasks.short_text.split

# 3. 查看切分的標籤統計與分類映射分布
uv run python -m tasks.short_text.stats \
  short-text.train.jsonl short-text.dev.jsonl short-text.test.jsonl \
  --mapping family

# 也可只查看合併檔
uv run python -m tasks.short_text.stats short-text.full.jsonl --mapping family

# 4. 訓練多標籤分類模型
uv run python -m tasks.short_text.train --mapping family

# 5. 單句或互動式情緒預測（可選 --threshold 與 --top-k）
uv run python -m tasks.short_text.predict --text "這部電影很好看！" --mapping family
uv run python -m tasks.short_text.predict --text "這部電影很好看！" --threshold 0.6 --top-k 3
uv run python -m tasks.short_text.predict --mapping family  # 互動模式
```

`stats.py` 接受 `annotations/` 或 `annotations/splits/` 內的檔名，不需輸入路徑。輸入兩個以上檔案時，各檔筆數占比以所有輸入檔案的筆數總和為分母。一般 label 占比以各檔總筆數為分母；映射後的 label 占比以可映射筆數為分母。多標籤資料的各項占比可合計超過 100%。

`split.py` 優先沿用 `source_split`。來源只有 train/test 時，若原 train 至少有兩筆，便依固定雜湊順序取約一成作 dev，原 test 保持不變。沒有 `source_split` 的來源則依來源 ID 固定切為 8:1:1。`source_split` 記錄來源原切分，最後的資料集切分由輸出檔名表示。自動分出的 dev 以單筆紀錄為單位；同作者、作品或討論串的來源須先依[切分互斥原則](../../data/text-collection-scope.md#原文保留與切分原則)確認適用性。

`train.py` 只讀三個切分檔，不會重新切分。來源標註變動後，依序重跑 `merge.py`、`split.py`、`train.py`。訓練產物包含各切分的特徵向量快取（`artifacts/short_text_<mapping>_<split>_vectors.pt`）與分類器權重（`artifacts/short_text_<mapping>_classifier.pt`）。訓練時比較檔案修改時間：哪個切分檔變動就重算哪個向量；訓練集變動則重訓分類頭；映射變動則全部重算並重訓。`--force` 會重算全部向量並重訓。

`predict.py` 預設判定門檻為 `--threshold 0.5`，並列出機率最高的前 `--top-k 5` 個情緒家族。高於門檻的標籤會在輸出前標記星號（★）。
