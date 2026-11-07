# 長文本情緒辨識任務

本目錄處理完整文章或對話的逐單位情緒分類資料，目前已完成 DailyDialog 的標註合併與切分。

## 實作狀態

| 檔案        | 目前內容                                     |
| ----------- | -------------------------------------------- |
| `common.py` | 任務路徑、JSONL 讀寫。內容相同時不重寫輸出。 |
| `merge.py`  | 讀取 DailyDialog 整合標註，產生任務合併檔。 |
| `split.py`  | 依 `source_split` 將完整對話分入 train、dev、test。 |
| `stats.py`  | 保留檔案，待訓練流程確定後實作。             |

## 資料流

`來源 annotations → merge → long-text.full.jsonl → split → train／dev／test`

輸入為 `data/sources/dailydialog/long_text/annotations.jsonl`。任務端直接使用這份正式標註的 `units[].labels`，不再解析候選歷史或對齊 prepared。標註整合方式見[共用序列格式](../../data/sequence-format.md#annotationsjsonl)。

合併與切分保留完整 record、unit 順序、fine 標註及標註中繼資料，不按單句去重。切分依來源 `source_split` 分檔，不重新抽樣。輸出位置由 `common.py` 定義：

```text
annotations/
├── long-text.full.jsonl
└── splits/
    ├── long-text.train.jsonl
    ├── long-text.dev.jsonl
    └── long-text.test.jsonl
```

上述檔案皆可重新產生，不提交 Git。

## 操作方式

在專案根目錄執行：

```bash
# 1. 合併來源整合標註
uv run python -m tasks.long_text.merge

# 2. 依來源切分產生 train／dev／test
uv run python -m tasks.long_text.split
```

來源 annotations 更新後，依序重跑上述指令。

## 模型檔與評估

訓練與評估共用 [config.toml](config.toml)，由 `taxonomy.mapping` 與 `train.use_pos_weight` 自動選擇 `artifacts/` 下的模型檔，不另外設定輸出或讀取檔名。例如 mapping 為 `go-compact` 時：

| `train.use_pos_weight` | 模型檔 |
| --- | --- |
| `false` | `long_text_go_compact.pt` |
| `true` | `long_text_go_compact_weighted.pt` |

相同 mapping 與加權開關的訓練會更新同一個模型檔，保存 dev loss 最低的 epoch。評估依相同設定選檔，再使用 checkpoint 保存的模型與 mapping 設定；`evaluate` 區段只設定 batch size、資料切分與門檻。選定版本尚未訓練時，評估不會自動改讀另一個版本。

```bash
uv run python -m tasks.long_text.train
uv run python -m tasks.long_text.evaluate
```

## 規格與來源

- 欄位與序列保存規則：[共用序列格式](../../data/sequence-format.md)。
- LLM 標註與正式整合：[長文本共用流程](../../data/long_text/README.md)。
- DailyDialog 準備、來源映射與驗收：[來源 README](../../data/sources/dailydialog/README.md)。
- 訓練映射由 config 選擇，合併與切分檔仍保存 fine 標註：[訓練映射](../../taxonomy/taxonomy-map.md)。
