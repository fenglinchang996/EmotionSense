# 短文本情緒辨識任務

本目錄負責短文本的多標籤情緒分類，涵蓋標註合併、切分、訓練、評估與互動推論。

## 檔案分工

| 檔案 | 職責 |
| --- | --- |
| `config.toml` | 資料集清單、分類對應、Embedding、模型、訓練與評估設定 |
| `common.py` | 任務路徑、JSONL 讀寫、設定與分類對應載入 |
| `merge.py` | 依 `config.toml` 的 `datasets` 清單合併來源 `annotations.jsonl` 並去重 |
| `split.py` | 呼叫共用流程，將完整 record 切分為 train／dev／test |
| `data.py` | 載入單一切分、套用分類對應並建立 DataLoader |
| `embedding.py` | 計算嵌入向量、驗證快取 metadata，並讀取或重建向量快取 |
| `model.py` | 嵌入向量多標籤分類器（`Classifier`） |
| `train.py` | 準備向量快取、訓練模型並保存最佳 dev loss 權重 |
| `evaluate.py` | 評估指定切分的 Micro／Macro 與各類別指標 |
| `predict.py` | 提供 `Predictor` 類別與互動式短文本 CLI 推論 |

## 資料流

`來源 annotations → merge → short-text.full.jsonl → split → train／dev／test`

輸入來源由 [config.toml](config.toml) 的 `[data].datasets` 指定（標註整合見[共用序列格式](../../data/sequence-format.md#annotationsjsonl)，合併與切分規則見[任務資料處理](../README.md)）。產物存於 `tasks/short_text/annotations/`（可重建，不提交 Git）：

```text
annotations/
├── short-text.full.jsonl
└── splits/
    ├── short-text.train.jsonl
    ├── short-text.dev.jsonl
    └── short-text.test.jsonl
```

合併檔與切分檔保留完整 `fine` 標籤。訓練與評估套用[分類對應](../../taxonomy/taxonomy-map.md)時，只保留對應後仍有目標標籤的資料，沒有剩餘標籤的樣本會略過。

## 操作方式

在專案根目錄執行：

```bash
# 1. 合併來源標註
uv run python -m tasks.short_text.merge

# 2. 產生 train／dev／test 切分
uv run python -m tasks.short_text.split
```

來源標註或 `config.toml` 的 `datasets` 更新後，依序重跑即可。

## 模型檔與評估

訓練、評估與推論共用 [config.toml](config.toml)，依 `taxonomy.mapping`、`taxonomy.mapping_version` 與 `train.use_pos_weight` 決定 `artifacts/` 下的模型檔名。例如使用 `go-compact` v2 時：

| `train.use_pos_weight` | 模型檔 |
| --- | --- |
| `false` | `short_text_go_compact_v2.pt` |
| `true` | `short_text_go_compact_v2_weighted.pt` |

向量快取位於 `artifacts/short_text_<split>_vector.pt`，以切分文本雜湊（`texts_sha256`）與編碼器設定檢查有效性；切換分類對應時可直接重用快取。訓練準備 `train`／`dev` 向量，評估依 `evaluate.split` 與 checkpoint 的 embedding 設定載入或重建快取。Checkpoint 另記錄 `data_metadata.split_sha256` 供回查。

```bash
uv run python -m tasks.short_text.train
uv run python -m tasks.short_text.evaluate
uv run python -m tasks.short_text.predict
```

## 相關文件

- [共用序列格式](../../data/sequence-format.md)
- [標註與整合流程](../../data/annotation/README.md)
- [GoEmotions 來源說明](../../data/sources/goemotions/README.md)
- [訓練分類對應](../../taxonomy/taxonomy-map.md)
