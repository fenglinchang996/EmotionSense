# 語料目錄

`data/` 負責文字語料的收集、爬取與清洗。各來源保留自己的原始格式，清洗後的純文字資料依適用型態輸出至各來源的 `prepared/`（例如 `short-text.jsonl`）。

## 來源目錄結構與準備規範

每個資料集位於 `data/sources/<dataset>/`，遵循以下標準結構：

```text
data/sources/<dataset>/
├── README.md               # 來源說明、欄位記錄與授權限制
├── source.json             # 原始檔案下載網址與 SHA-256 校驗碼
├── raw/                    # 原始檔案（保留原貌，不提交 Git）
├── structured/             # （選用）解析自 raw/ 的結構化中間檔（例如逐篇 JSON，不提交 Git）
├── prepare.py              # （按需建立）語料清洗與轉換腳本
└── prepared/               # （按需產生）供下游任務讀取的標準語料（不提交 Git）
    ├── short-text.jsonl    # 短文本
    ├── long-text.jsonl     # 長文本（按任務需求擴充）
    └── dialogue.jsonl      # 對話（按任務需求擴充）
```

### `structured/` 中間結構（選用）

當來源原始檔為非結構化或複合格式（如 PTT 原始 HTML、網頁爬蟲、影視劇本字幕串）時，可建立 `structure.py` 將其解析為保留完整原文結構（如發文者、時間、段落、推文串）的中間 JSON 存入 `structured/`。此目錄具備可重建性，不提交 Git。

### `prepare.py` 職責與格式約定

`prepare.py` 依任務需求建立。執行指令一律為：`uv run python -m data.sources.<dataset>.prepare`。

腳本從 `raw/`（或 `structured/`）讀取資料並轉換至 `prepared/`，必須遵守以下契約：

1. **單一文字唯一**：相同文字只保留一筆，避免重複。
2. **穩定唯一的 `record_id`**：每筆文字分配一個能回查原始資料的字串 ID（例如 `CVAS-0001`）。
3. **過濾無效內容**：剔除空白文字與不可解碼的亂碼。
4. **輸出格式**（UTF-8 JSONL，每行一個 JSON 物件）：

   - **短文本（`prepared/short-text.jsonl`）**：

     ```json
     {
       "text": "這部電影很好看",
       "source": { "dataset": "<dataset>", "record_id": "0001" }
     }
     ```

     `text` 保留原始單位的完整文字（非空白字串），不依參考長度拆句；`source.dataset` 與 `source.record_id` 為回查溯源資訊。

   - **長文本與對話**：未來依各任務契約輸出至 `prepared/long-text.jsonl` 或 `prepared/dialogue.jsonl`。

可參考 [data/sources/chinese_emobank/prepare.py](sources/chinese_emobank/prepare.py) 作為短文本準備實作範本。

## 保存原則

- 原始資料存於各來源 `raw/`，保留來源原貌，不提交 Git；來源網址與校驗碼記錄於 `source.json`，讓資料可追溯或重新取得。
- 可重建的解析（`structured/`）與準備結果（`prepared/`）按需產生，不提交 Git。
- 資料取得狀態與限制以[來源總表](text-source-acquisition-plan.md)為準。

個別來源的檔案安排與操作方法，見其來源目錄下的說明或程式。

## 規劃文件

- [文本收集範圍](text-collection-scope.md)：文本結構、文類與主題。
- [文本資料來源總表](text-source-acquisition-plan.md)：來源、取得狀態、適用階段與限制。
- [語料規劃與準備計畫](text-data-plan.md)：語料收集與清洗流程。
