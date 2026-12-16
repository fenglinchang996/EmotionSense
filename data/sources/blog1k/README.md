# Blog-1K

Blog-1K 是英文部落格文章語料，發布於 [Zenodo v1.1](https://zenodo.org/records/7455623)，下載網址與 SHA-256 見 [source.json](source.json)。`raw/blog1000.csv.gz` 共有 20,166 篇文章（欄位為 `id`、`text`、`split`），其中 `id` 為作者 ID、`split` 為來源作者辨識任務切分，沒有原始情緒標籤。

## 處理流程與規則

在專案根目錄依序執行：

```bash
uv run python -m data.common.download blog1k
uv run python -m data.sources.blog1k.structure
uv run python -m data.sources.blog1k.extract
uv run python -m data.sources.blog1k.prepare
```

1. **`structure.py`（`raw/` → `structured/`）**：讀取壓縮檔並按來源切分輸出 `structured/{train,dev,test}.jsonl`（`validation` 對應 `dev`），維持 CSV 原順序且不移除重複。每篇文章為一筆 `article`，每個 unit 為切出的一句；`source.record_id` 採 `<作者 id>/row-<CSV 一基列號>`（例如 `2606225/row-000001`）。切句前先解碼 HTML 實體並合併連續空白（保留原始 `raw_text` 與每個 unit 的 `start`/`end` 偏移量），依 `. ? ! …` 切句並處理常見縮寫、句尾引號與表情符號。
2. **`extract.py`（`structured/` → `extracted.jsonl`）**：透過[共用準備流程](../../README.md#共用語料準備流程)讀取三份 structured，執行以下清理並輸出 19,344 篇文章：
   - 移除 `urlLink` 及 `http://`、`https://`、`www.` 開頭的網址，保留前後文字與句尾標點。
   - 移除非排版用途的 ASCII 控制字元，合併連續空白並去除首尾空白；大小寫、拼字、拉長字與符號原樣保留。
   - 剔除清理後的空句，整篇皆無剩餘句子時才排除文章。
   - 以清理後的全文句子序列進行整篇精確比對並移除重複，優先保留 `test → dev → train` 與較早出現的紀錄（文內重複句保留）。
3. **`prepare.py`（`extracted.jsonl` → `prepared.jsonl`）**：驗證並選取標準欄位後，以固定 seed `42` 打亂文章順序，讓前期標註批次涵蓋各切分（文內句序、`record_id` 與 `source_split` 不變）。建立標註 run 後請維持 `prepared.jsonl` 不變，以符合雜湊檢查。

來源測試：

```bash
uv run python -m unittest data.sources.blog1k.test_structure
```

## 標註進度與授權

已完成 `annotation_runs/fine-2026-11-22/`（模型 `gpt-6.2-sol`、reasoning `medium`、每批 20 篇）全量 19,344 篇文章（473,728 句）標註並整合至 `annotations.jsonl`。

資料集發布頁標示 ISC 授權，實際使用前仍需留意原始部落格文章的版權條件。
