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
   直接沿用原資料列的 Reddit 留言 ID（例如 `eebbqej`）。`source.dataset`（`goemotions`）與 `source.record_id` 用於回查來源，決策歷史依[共用規範](../../README.md#歷史分組與最新決策)分組。

3. **`neutral` 標籤衝突處理**：
   - 經核對原始單一標註者評分（`goemotions_[1-3].csv`），每位個別標註者從未將 `neutral` 與其他情緒並列。
   - 官方切分檔（`*.tsv`）中的共存（共 1,742 筆），係因多位標註者（3～5 位）的投票獨立達到共識門檻（$\ge 2$ 票）所致。
   - 專案分類標準中 `neutral` 為互斥狀態（`exclusive: true`）。為遵循規範並保留具體情緒線索，本專案處理原則為：**若同時帶有具體情緒，則剔除 neutral 保留情緒；只有在完全無其他情緒時才標記為 neutral**。

4. **分類映射契合度**：
   GoEmotions 的 28 個標籤全數包含在 [`taxonomy/taxonomy-fine.jsonl`](../../../taxonomy/taxonomy-fine.jsonl) 中，並可 100% 透過 [`taxonomy/mapping-fine-to-family-v1.json`](../../../taxonomy/mapping-fine-to-family-v1.json) 收攏為 41 類情緒家族，無任何未映射類別。

## 操作指令

在專案根目錄依序執行：

```bash
# 1. 清洗與去重，輸出標準短文本語料
uv run python -m data.sources.goemotions.prepare --task short_text

# 2. 匯入官方標籤
uv run python -m data.sources.goemotions.short_text.import_annotations

# 3. 執行語料與標註格式出廠驗收
uv run python -m data.common.annotation_inspect goemotions
```

`short_text/import_annotations.py` 先核對官方原文與 prepared，再依本頁的 neutral 衝突處理方式轉換標籤。匯入版本固定為 `fine`，透過共用保存工具寫入時間及「匯入 GoEmotions 官方標籤」原因。官方標籤保留 `labeler.kind=human`，新匯入預設 `verified=false`，只有依本專案標準覆核後才以共用確認流程設為 true。重匯入不授予或撤銷既有的專案覆核狀態。首次匯入建立決策，重跑時相同決策略過，不補寫舊紀錄的時間與原因；若與既有修訂不同，會列出衝突 Id 並停止本批寫入。明確改標與人工確認使用[共用決策操作](../../README.md#批次保存與唯讀驗收)。
