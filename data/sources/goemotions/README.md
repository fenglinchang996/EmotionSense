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

## 原始資料特性與去重

1. **資料筆數與去重**：
   原始三份切分合計 54,263 則 Reddit 留言。全量資料中存在 269 筆完全相同的留言文字（不重複文字共 53,994 筆）。依本專案規範，`short_text/prepared.jsonl` 相同文字只保留一筆。去重時依 `train` $\to$ `dev` $\to$ `test` 順序優先保留首筆出現者：
   - `train`：43,227 筆（排除 183 筆重複）
   - `dev`：5,382 筆（排除 44 筆重複）
   - `test`：5,385 筆（排除 42 筆重複）
   - 總計保留：53,994 筆。

2. **`record_id` 編碼**：
   直接沿用原資料列的 Reddit 留言 ID（例如 `eebbqej`）。`source.dataset`（`goemotions`）與 `source.record_id` 用於回查來源，決策歷史依[共用規範](../../short-text-format.md#文字對齊與沿用)分組。

3. **`neutral` 標籤衝突處理**：
   - 經核對原始單一標註者評分（`goemotions_[1-3].csv`），每位個別標註者從未將 `neutral` 與其他情緒並列。
   - 官方切分檔（`*.tsv`）中的共存（共 1,742 筆），係因多位標註者（3～5 位）的投票獨立達到共識門檻（$\ge 2$ 票）所致。
   - 專案分類標準中 `neutral` 為互斥狀態（`exclusive: true`）。為遵循規範並保留具體情緒線索，本專案處理原則為：**若同時帶有具體情緒，則剔除 neutral 保留情緒；只有在完全無其他情緒時才標記為 neutral**。

4. **原標籤與專案分類**：
   原標籤定義見 [GoEmotions 分類](../../../taxonomy/taxonomy-go.jsonl)。現有匯入工具依同名 ID 與上述 neutral 規則轉為 `fine`；同名不代表兩套定義完全相同，後續覆核依專案分類判斷。訓練輸出與映射覆蓋以[訓練映射](../../../taxonomy/taxonomy-map.md#訓練映射)為準。

## 操作指令

在專案根目錄依序執行：

```bash
# 1. 清洗與去重，輸出標準短文本語料
uv run python -m data.sources.goemotions.prepare --task short_text

# 2. 匯入官方標籤
uv run python -m data.sources.goemotions.short_text.import_annotations

# 3. 執行語料與標註格式出廠驗收
uv run python -m data.short_text.annotation_inspect goemotions
```

`short_text/import_annotations.py` 先核對官方原文與 prepared，再依本頁的 neutral 規則轉換標籤。匯入版本固定為 `fine`，標註者記為 human，保存原因為「匯入 GoEmotions 官方標籤」。重匯入保留既有專案覆核狀態；若與既有修訂衝突，列出衝突 ID 並停止本批寫入。其餘保存與確認方式依[共用決策操作](../../README.md#批次保存與唯讀驗收)。
