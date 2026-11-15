# 短文本情緒辨識任務

本目錄處理短文本的多標籤情緒分類資料，以短文本資料來源完成標註合併、切分、訓練、評估與推論。

## 檔案分工

| 檔案           | 內容                                                                        |
| -------------- | --------------------------------------------------------------------------- |
| `config.toml`  | 資料集清單、分類對應、Embedding、模型結構、訓練與評估設定。                 |
| `common.py`    | 任務路徑、JSONL 讀寫、設定與分類對應載入。                                  |
| `merge.py`     | 依 `config.toml` 的 `datasets` 清單讀取來源 `annotations.jsonl` 並去重。    |
| `split.py`     | 依 `source_split`（無則依來源 ID 固定按 8:1:1）分入 train、dev、test。      |
| `embedding.py` | 載入 EmbeddingGemma 編碼器、計算句向量與快取 `metadata`（`texts_sha256`）。 |
| `model.py`     | 單句向量多標籤分類器（`Classifier`）。                                      |
| `train.py`     | 建立／讀取向量快取、訓練模型並保存最佳 dev loss 權重。                      |
| `evaluate.py`  | 評估指定切分之整體 Micro／Macro 與各類別指標。                              |
| `predict.py`   | 載入訓練完成的模型進行互動式短文本情緒預測。                                |

## 資料流

`來源 annotations → merge → short-text.full.jsonl → split → train／dev／test`

輸入由 [config.toml](config.toml) 的 `[data] datasets` 指定（讀取對應的 `data/sources/<dataset>/annotations.jsonl`）。標註整合方式見[共用序列格式](../../data/sequence-format.md#annotationsjsonl)。

合併時依 unit 文字跨來源去重，切分優先沿用 `source_split`，無固定切分時依 `dataset:record_id` 雜湊固定分入 `train`、`dev`、`test`：

```text
annotations/
├── short-text.full.jsonl
└── splits/
    ├── short-text.train.jsonl
    ├── short-text.dev.jsonl
    └── short-text.test.jsonl
```

上述檔案皆可重新產生，不提交 Git。

## 操作方式

在專案根目錄執行：

```bash
# 1. 合併 config.toml 指定的來源整合標註
uv run python -m tasks.short_text.merge

# 2. 產生 train／dev／test 切分
uv run python -m tasks.short_text.split
```

來源 annotations 或 `config.toml` 的 `datasets` 更新後，依序重跑上述指令。

## 模型檔與評估

訓練、評估與預測共用 [config.toml](config.toml)，由 `taxonomy.mapping` 與 `train.use_pos_weight` 自動選擇 `artifacts/` 下的模型檔。例如 mapping 為 `go-compact` 時：

| `train.use_pos_weight` | 模型檔                              |
| ---------------------- | ----------------------------------- |
| `false`                | `short_text_go_compact.pt`          |
| `true`                 | `short_text_go_compact_weighted.pt` |

向量快取存於 `artifacts/short_text_<split>_vector.pt`，以切分文本內容的 `texts_sha256` 與編碼器設定檢查有效性；切換分類對應時可直接重用同一份向量快取。

```bash
# 訓練模型
uv run python -m tasks.short_text.train

# 評估模型
uv run python -m tasks.short_text.evaluate

# 互動式預測
uv run python -m tasks.short_text.predict
```

## 規格與來源

- 欄位與序列保存規則：[共用序列格式](../../data/sequence-format.md)。
- LLM 標註與正式整合：[標註與整合流程](../../data/annotation/README.md)。
- GoEmotions 準備與來源對應：[來源 README](../../data/sources/goemotions/README.md)。
- 分類對應：[分類對應](../../taxonomy/taxonomy-map.md)。
