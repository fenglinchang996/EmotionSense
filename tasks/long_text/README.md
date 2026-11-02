# 長文本序列任務

本目錄處理完整文章或對話的逐單位情緒分類資料。第一個來源是 DailyDialog，直接讀取來源整合後的 `data/sources/dailydialog/long_text/annotations.jsonl`。

## 實作狀態

| 檔案 | 目前內容 |
| --- | --- |
| `common.py` | 任務路徑、JSONL 讀寫。內容相同時不重寫輸出。 |
| `merge.py` | 合併流程骨架，尚無可執行入口。 |
| `split.py` | 切分流程骨架，尚無可執行入口。 |
| `stats.py` | 保留檔案，待訓練流程確定後實作。 |

## 資料流

`來源 annotations → merge → long-text.full.jsonl → split → train／dev／test`

合併與切分保留完整 record、unit 順序、fine 標註及標註中繼資料。切分依來源 `source_split` 分檔。輸出位置由 `common.py` 定義：

```text
annotations/
├── long-text.full.jsonl
└── splits/
    ├── long-text.train.jsonl
    ├── long-text.dev.jsonl
    └── long-text.test.jsonl
```

## 規格與來源

- 欄位與序列保存規則：[共用序列格式](../../data/sequence-format.md)。
- DailyDialog 準備、標註匯入及來源驗收：[來源 README](../../data/sources/dailydialog/README.md)。
- 訓練採用 fine → basic：[訓練映射](../../taxonomy/taxonomy-map.md)。
