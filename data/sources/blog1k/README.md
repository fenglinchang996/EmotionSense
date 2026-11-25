# Blog-1K

Blog-1K 是英文部落格文章語料，原始檔由作者發布於 [Zenodo v1.1](https://zenodo.org/records/7455623)。下載網址與 SHA-256 見 [source.json](source.json)。`raw/blog1000.csv.gz` 保留下載時的原始壓縮檔，不提交 Git。

壓縮檔共有 20,166 筆文章，欄位為 `id`、`text`、`split`。`id` 是作者 ID，同一 ID 對應多篇文章；`split` 是來源提供的作者辨識任務切分。原始檔沒有情緒標籤。

## 結構化

在專案根目錄執行：

```bash
uv run python -m data.sources.blog1k.structure
```

`structure.py` 讀取原始壓縮檔，按來源切分輸出 `structured/train.jsonl`、`dev.jsonl`、`test.jsonl`，各檔內維持 CSV 的原始資料列順序。每篇文章是一筆 `article`，每個 unit 是程式切出的一句。`source.record_id` 為 `<作者 id>/row-<原始 CSV 全檔的一基資料列序號>`，例如 `2606225/row-000001`；同作者的不同文章仍有不同 ID。`source_split` 沿用來源切分，其中 `validation` 對應 `dev`。原始 `id`、資料列序號及原文保留在 structured 的額外欄位，供回查；來源切分不要求作者互斥。

切句前會解碼 HTML 實體、將連續空白合為一個空白，並保留未轉換的 `raw_text`。句尾使用 `. ? ! …` 及其連續組合，不要求下一句大寫；句尾引號留在前一句，常見縮寫與姓名縮寫中的句點不切。表情符號跟隨前一句，沒有句尾標點的最後一段仍保留。`urlLink` 原樣保留，structure 不去重。每個 unit 的 `start`、`end` 對應 structured 中正規化後的完整 `text`；後續的 prepare 只保留標準欄位。

## 擷取與準備

在專案根目錄依序執行：

```bash
uv run python -m data.sources.blog1k.extract
uv run python -m data.sources.blog1k.prepare
```

`extract.py` 透過[共用擷取流程](../../common/processing.py)讀取三份 structured，依下列規則清理句子：

- 移除完整的 `urlLink`，以及 `http://`、`https://`、`www.` 開頭的網址，保留周圍文字與句尾標點。
- 移除非排版用途的 ASCII 控制字元，將連續空白整理成一個空格並去除首尾空白。
- 移除清理後的空句，整篇沒有剩餘句子時才排除文章。`??`、`!!!`、表情符號與數字仍保留。
- 依清理後所有句子的文字與順序進行整篇精確去重，優先保留 `test → dev → train`，同 split 保留來源順序較前的一篇。文章內的重複句保留。

保留文章的 `record_id`、`source_split` 與剩餘句序。`raw_text`、全文 `text` 及 unit 的 `start`／`end` 仍指向 structured 的來源內容與原句範圍，unit 的 `text` 才是清理後文字。大小寫、拼字、拉長字、尖括號內容、亂碼與網站尾語不另行改寫。

`prepare.py` 選取並驗證標準欄位後，以固定 seed `42` 打亂文章順序，讓標註的前期批次可包含不同來源切分。每篇文章內的句序、`record_id` 與 `source_split` 不變。同一份 extracted 輸入重跑會得到相同順序；標註 run 建立後不要更動 prepared，因為 run 會檢查其檔案雜湊。

資料集發布頁標示 ISC 授權；原始部落格文章的使用條件仍須核對。
