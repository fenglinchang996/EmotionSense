# Blog-1K

Blog-1K 是英文部落格文章語料，原始檔由作者發布於 [Zenodo v1.1](https://zenodo.org/records/7455623)。下載網址與 SHA-256 見 [source.json](source.json)。`raw/blog1000.csv.gz` 保留下載時的原始壓縮檔，不提交 Git。

壓縮檔共有 20,166 筆文章，欄位為 `id`、`text`、`split`。`id` 是作者 ID，同一 ID 對應多篇文章；`split` 是來源提供的作者辨識任務切分。原始檔沒有情緒標籤。

## 結構化

在專案根目錄執行：

```bash
uv run python -m data.sources.blog1k.structure
```

`structure.py` 讀取原始壓縮檔，依 CSV 資料列順序輸出 `structured/articles.jsonl`，每篇文章是一筆 `article`，每個 unit 是程式切出的一句。`source.record_id` 為 `<作者 id>/row-<一基資料列序號>`，例如 `2606225/row-000001`；同作者的不同文章仍有不同 ID。`source_split` 沿用來源切分，其中 `validation` 對應 `dev`。原始 `id`、資料列序號及原文保留在 structured 的額外欄位，供回查；來源切分不要求作者互斥。

切句前會解碼 HTML 實體、將連續空白合為一個空白，並保留未轉換的 `raw_text`。句尾使用 `. ? ! …` 及其連續組合，不要求下一句大寫；句尾引號留在前一句，常見縮寫與姓名縮寫中的句點不切。表情符號跟隨前一句，沒有句尾標點的最後一段仍保留。`urlLink` 原樣保留，structure 不去重。每個 unit 的 `start`、`end` 對應 structured 中正規化後的完整 `text`；後續的 prepare 只保留標準欄位。

資料集發布頁標示 ISC 授權；原始部落格文章的使用條件仍須核對。
