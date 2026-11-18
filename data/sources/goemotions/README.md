# GoEmotions

本專案使用 Google Research [GoEmotions](https://github.com/google-research/google-research/tree/master/goemotions) 的官方版本；原始網址與各檔 SHA-256 記在 [source.json](source.json)。`raw/` 保留取得時的檔案內容。

| 檔案 | 內容 | 用途 |
| --- | --- | --- |
| `train.tsv` | 官方訓練集切分（43,410 筆） | 短文本語料與官方切分 |
| `dev.tsv` | 官方驗證集切分（5,426 筆） | 短文本語料與官方切分 |
| `test.tsv` | 官方測試集切分（5,427 筆） | 短文本語料與官方切分 |
| `emotions.txt` | 27 種情緒加 neutral，共 28 類順序 | 標籤索引對照 |
| `ekman_mapping.json` | 官方 6 類 Ekman 映射 | 分類對照參考 |
| `sentiment_mapping.json` | 官方正負向對照 | 分類對照參考 |
| `goemotions_[1-3].csv` | 全量單一標註者原始評分（共約 21 萬次標註） | 複查多評標註與共識 |

## 處理流程與規則

1. **`structure.py`（`raw/` $\to$ `structured/`）**：
   讀取 `emotions.txt` 與 `train.tsv`、`dev.tsv`、`test.tsv`，將逗號分隔的標籤索引轉為原始英文名稱陣列 `original_labels`，輸出 `structured/{train,dev,test}.jsonl`。採用[共用中間格式](../../sequence-format.md#structured-與-extracted)，`source.dataset` 為 `goemotions`，`source.record_id` 沿用 TSV ID，`kind` 為 `short_text`，`source_split` 沿用檔案切分，每筆一個 unit，`speaker_id` 為 `null`。保留原始筆數、文字與標籤順序，不清理或去重。

2. **`extract.py`（`structured/` $\to$ `extracted.jsonl`）**：
   依 `train` $\to$ `dev` $\to$ `test` 順序讀取。來源的 `clean_record` 移除文字前後空白、排除空文字，整筆沒有 unit 時跳過。共用流程使用 `text_sequence_key` 跨切分去重，原始 54,263 筆保留 53,993 筆。同文字但標籤不同時仍保留第一筆，不合併標籤。內部空白、標點、拼字與大小寫原樣保留。

3. **`prepare.py`（`extracted.jsonl` $\to$ `prepared.jsonl`）**：
   呼叫[共用準備流程](../../README.md#共用語料準備流程)選取並驗證標準欄位，輸出 `prepared.jsonl`。文字、原始標籤、說話者、來源資訊與順序原樣保留。

4. **標籤對應與 `neutral` 互斥處理（`integrate`）**：
   對照表定義於 [label_mapping.json](label_mapping.json)，其中原始 `grief` 對應為 fine 的 `sadness`。官方切分檔中少數留言因多位標註者投票共識而同時帶有具體情緒與 `neutral`；執行 [`data.annotation.integrate`](../../annotation/README.md) 時，`map_original_labels` 會自動保留具體情緒並剔除 `neutral`，只在完全無其他情緒時標記為 `neutral`。

## 操作指令

在專案根目錄依序執行：

```bash
# 1. 將原始 TSV 與標籤索引轉為 structured/{train,dev,test}.jsonl
uv run python -m data.sources.goemotions.structure

# 2. 清理空白並去重，輸出 extracted.jsonl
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
