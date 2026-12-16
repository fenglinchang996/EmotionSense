# GoEmotions

本專案使用 Google Research [GoEmotions](https://github.com/google-research/google-research/tree/master/goemotions) 官方版本，下載網址與各檔 SHA-256 見 [source.json](source.json)。

| 檔案                     | 內容                                       | 用途                 |
| ------------------------ | ------------------------------------------ | -------------------- |
| `train.tsv`              | 官方訓練集切分（43,410 筆）                | 短文本語料與官方切分 |
| `dev.tsv`                | 官方驗證集切分（5,426 筆）                 | 短文本語料與官方切分 |
| `test.tsv`               | 官方測試集切分（5,427 筆）                 | 短文本語料與官方切分 |
| `emotions.txt`           | 27 種情緒加 neutral，共 28 類順序          | 標籤索引對照         |
| `ekman_mapping.json`     | 官方 6 類 Ekman 映射                       | 分類對照參考         |
| `sentiment_mapping.json` | 官方正負向對照                             | 分類對照參考         |
| `goemotions_[1-3].csv`   | 全部單一標註者原始評分（共約 21 萬次標註） | 複查多評標註與共識   |

## 處理流程與規則

1. **`structure.py`（`raw/` → `structured/`）**：
   讀取 `emotions.txt` 與 `train.tsv`、`dev.tsv`、`test.tsv`，將標籤索引轉為原始英文名稱陣列 `original_labels`，輸出 `structured/{train,dev,test}.jsonl`。採用[共用中間格式](../../sequence-format.md#structured-與-extracted)，`source.record_id` 沿用 TSV ID，`kind` 為 `short_text`，`source_split` 沿用檔案切分，每筆一個 unit、`speaker_id` 為 `null`，保留原始筆數、文字與標籤順序。

2. **`extract.py`（`structured/` → `extracted.jsonl`）**：
   依 `train → dev → test` 順序讀取。`clean_record` 去除文字首尾空白並排除空文字（保留內部空白、標點、拼字與大小寫），再以 `text_sequence_key` 跨切分移除重複，54,263 筆中保留 53,993 筆（重複文字保留最先出現的一筆及其原標籤）。

3. **`prepare.py`（`extracted.jsonl` → `prepared.jsonl`）**：
   呼叫[共用準備流程](../../README.md#共用語料準備流程)選取並驗證標準欄位，輸出 `prepared.jsonl`。

4. **標籤對應與 `neutral` 互斥處理（`integrate`）**：
   對照表定義於 [label_mapping.json](label_mapping.json)，其中原始 `grief` 對應至 fine 的 `sadness`。官方切分檔中少數留言因多人投票同時帶有具體情緒與 `neutral`，執行 [`data.annotation.integrate`](../../annotation/README.md) 時會自動保留具體情緒並移除 `neutral`，僅在無其他情緒時標記為 `neutral`。

## 操作指令

在專案根目錄依序執行：

```bash
# 1. 將原始 TSV 與標籤索引轉為 structured/{train,dev,test}.jsonl
uv run python -m data.sources.goemotions.structure

# 2. 清理空白並移除重複，輸出 extracted.jsonl
uv run python -m data.sources.goemotions.extract

# 3. 轉為標準 prepared.jsonl
uv run python -m data.sources.goemotions.prepare

# 4. 整合為 annotations.jsonl
uv run python -m data.annotation.integrate goemotions --source-only
```

來源流程測試：

```bash
uv run python -m unittest data.sources.goemotions.test_pipeline
```
