# 任務資料處理

[processing.py](processing.py) 提供各任務共用的合併、去重與切分邏輯。各任務的 `merge.py`、`split.py` 負責載入設定與指定輸出路徑。

## 合併與去重

依任務 `config.toml` 的 `[data].datasets` 順序讀取 `data/sources/<dataset>/annotations.jsonl`，依各檔案內的順序合併。

去重 key 包含 `kind`、完整有序文字序列與說話者關係。說話者 ID 在每筆 record 內依首次出現順序編號，例如 `A/B/A` 與 `X/Y/X` 都對應 `0/1/0`，但與 `A/A/B` 不同。`null` 保持未知，不當成已知人物。文字直接比較，不另外正規化空白或大小寫。

相同 key 只保留第一筆 record，包含其標籤、來源切分與中繼資料，不合併重複筆的標籤。去重以完整 record 為單位，不刪除序列內重複的句子或發言。

## 切分

優先沿用 `source_split`。欄位為 `null` 或缺少時，以 `dataset:record_id` 的 SHA-256 雜湊分桶，按約 8:1:1 分入 train、dev、test，結果不受輸入順序影響。其他不合法的切分值會報錯。

完整 record 及其 units 一起切分，不更動文字、標籤與中繼資料。若多筆 record 屬於同一作品或討論串，來源端應依[原文保留與切分原則](../data/text-collection-scope.md#原文保留與切分原則)提供一致的 `source_split`。

## 任務入口

- [短文本](short_text/README.md)
- [長文本與多輪對話](long_text/README.md)
