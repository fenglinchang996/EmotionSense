# 語料目錄

`data/` 負責文字語料的收集、爬取與清洗，並保存各來源的情緒標註決策。原始資料由來源共用，任務專用程式與產物放在來源的任務子目錄。各任務以 `prepared.jsonl` 保存準備結果、`annotations.jsonl` 保存標註決策。F／G／T 收集範圍統計獨立存於任務的 `scope/`，不進入標註與訓練管線。

## 來源目錄結構與準備規範

每個資料集位於 `data/sources/<dataset>/`，遵循以下標準結構：

```text
data/sources/<dataset>/
├── README.md               # 來源說明、操作方式與授權限制
├── source.json             # 按需提供下載網址與 SHA-256 校驗碼
├── raw/                    # 共用原始檔案（保留原貌，不提交 Git）
├── structured/             # 按需提供完整原文結構（不提交 Git）
├── crawl.py                # 按需提供來源取得工具
├── structure.py            # 按需提供原始格式解析工具
├── prepare.py              # 統一入口，依 --task 轉交任務實作
└── short_text/
    ├── extract.py          # 建議提供，擷取文字與穩定 Id
    ├── prepare.py          # 短文本專用的準備與驗收規則
    ├── candidates.jsonl    # 按需產生中間候選（不提交 Git）
    ├── prepared.jsonl      # 供下游任務讀取的標準語料（不提交 Git）
    ├── annotations.jsonl   # 情緒標註決策與文字修訂歷史
    ├── annotation_pending.py   # 按需提供待標註清單工具
    ├── annotation-pending.jsonl # 按需產生待標註清單（不提交 Git）
    ├── classify_scope.py   # 按需提供獨立 F／G／T 統計工具
    └── scope/              # 按需保存獨立分類結果（不提交 Git）
        └── short-text-scope.<模型或規則>.jsonl
```

只建立來源實際支援的任務目錄。新增長文本流程時，在來源下建立與 `short_text/` 同層的 `long_text/`，由自己的 `prepare.py` 產出 `prepared.jsonl`。原始資料與完整結構不按任務複製。

來源根目錄的 `prepare.py` 只負責選擇任務，不包含清洗或標註規則。執行 `uv run python -m data.sources.<dataset>.prepare --task short_text` 會轉交給 `short_text/prepare.py`，其餘參數原樣傳入。也可直接執行 `uv run python -m data.sources.<dataset>.short_text.prepare`；任務專用參數以此指令加上 `--help` 查看。

### `structured/` 中間結構（選用）

當來源原始檔為非結構化或複合格式（如 PTT 原始 HTML、網頁爬蟲、影視劇本字幕串）時，可建立 `structure.py` 將其解析為保留完整原文結構（如發文者、時間、段落、推文串）的中間 JSON 存入 `structured/`。此目錄具備可重建性，不提交 Git。

### 短文本準備流程

語料準備的內部清洗方式容許各來源因應原始格式彈性實作；`short_text/extract.py` 擷取與中間篩選為軟性建議流程。所有短文本來源對外遵守同一項硬性契約：最終由 `short_text/prepare.py` 驗收並輸出合規的 `short_text/prepared.jsonl`。

標準建議步驟如下（任務工具的指令形式為 `uv run python -m data.sources.<dataset>.short_text.<module>`）：

1. `short_text/extract.py`（建議）：從 `raw/` 或 `structured/` 產生 `short_text/candidates.jsonl`。每筆含 `text`、`source`（`dataset`、`record_id`）；來源有適用的固定切分時，也帶入 `source_split`。
2. 篩選（選用）：若推文或文本需經長度或品質篩選，可在中間執行，並在來源 README 記錄方式與決策檔。
3. `short_text/prepare.py`（必備）：輸出標準 `short_text/prepared.jsonl`，不呼叫模型。

需要獨立確認資料收集範圍（F／G／T）時，由來源獨立產出 `short_text/scope/short-text-scope.<模型或規則>.jsonl`，以穩定 Id 對應分類。每筆的 `scope` 只含 `formats`、`genres`、`topics`，不記模型名稱；模型或規則標在檔名。此檔為獨立評估語料分布之用，不提交 Git，prepared、標註與訓練流程均不讀取它。

以 `uv run python -m data.common.scope_inspect <dataset>` 統計獨立 scope 檔。加上 `--record-id <Id>` 可按 Id 對照 prepared 的原文與 scope；若有多份分類檔，以 `--scope-file <檔案>` 指定。查詢時才讀 prepared，不會寫回資料。

各階段遵守以下契約：

1. **準備結果的文字唯一**：`short_text/prepared.jsonl` 中相同文字只保留一筆，避免重複；`short_text/candidates.jsonl` 可保留重複文字的來源 Id 供回查。
2. **穩定唯一的 `record_id`**：每筆文字分配一個能回查原始資料的字串 Id（例如 `CVAS-0001`）。
3. **過濾無效內容**：剔除空白文字與不可解碼的亂碼。
4. **輸出格式**（UTF-8 JSONL，每行一個 JSON 物件）：

   - **短文本（`short_text/prepared.jsonl`）**：

     ```json
     {
       "text": "這部電影很好看",
       "source": { "dataset": "<dataset>", "record_id": "0001" }
     }
     ```

     `text` 保留原始單位的完整文字（非空白字串），不依參考長度拆句；`source.dataset` 與 `source.record_id` 為回查溯源資訊。

     `source_split` 是可選的頂層欄位。來源已有適用於本任務的固定切分時，`short_text/prepare.py` 須在每筆紀錄填入 `train`、`dev` 或 `test`，並將來源使用的 `validation` 等名稱統一為 `dev`。沒有可用切分時，整個來源都省略此欄位。來源的 `README.md` 記錄是否沿用既有切分及其切分單位。

   - **長文本與對話**：資料契約另行定義，短文本的整筆標註規則不直接套用到逐句或逐發話標註。

可參考 [Chinese EmoBank](sources/chinese_emobank/README.md) 的來源流程。

### 短文本情緒標註決策

標註結果存於 `data/sources/<dataset>/short_text/annotations.jsonl`，使用 UTF-8 JSONL，每行一個 JSON 物件。情緒標註只依 prepared 的整筆 `text` 判斷，`source` 用來對回原文。

```json
{
  "text": "這部電影很好看",
  "source": { "dataset": "example_dataset", "record_id": "0001" },
  "labels": ["approval"],
  "taxonomy_version": "fine",
  "verified": false,
  "evidence": "「很好看」是說話者對電影的肯定評價。",
  "labeler": {
    "kind": "llm",
    "model": "example-model",
    "reasoning": "think=false"
  }
}
```

| 欄位               | 規則                                                                                                                                                                                      |
| ------------------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `text`、`source`   | 保存標註時的原文與來源 Id，用於發現同 Id 的文字修訂。                                                                                                                                     |
| `source_split`     | 不寫入決策檔；合併時從最新 prepared 取得。                                                                                                                                                |
| `labels`           | 非空、無重複的分類 `id` 陣列，依 `taxonomy_version` 定義判斷。`neutral` 與 `unknown` 必須各自單獨使用。                                                                                   |
| `taxonomy_version` | 標註使用的分類識別名稱（如 `"fine"`）。                                                                                                                                                   |
| `verified`         | 人工檢查並認可整組標籤後設為 `true`；尚未經人工認可的 LLM 標註為 `false`。                                                                                                                |
| `evidence`         | LLM 標註時必填（人工標註可選），直接指出各個已選標籤對應的原文片段與原因（或判為 `neutral`／`unknown` 的原因），不寫未選標籤的排除過程。人工改標時須同步修正或移除此欄。                  |
| `labeler`          | 標籤產生者資訊：`kind`（`"llm"` 或 `"human"`）、`model`（模型名稱或 `null`）、`reasoning`（思考設定或 `null`）。人工僅認可 LLM 標籤時仍保留 `llm`；人工自行標註或改標籤時才改為 `human`。 |

只有來源 Id、原文與分類版本都與最新決策相同時才沿用。任一項不同就重新標註，不依相似文字搬用標籤。同一 Id 的文字修訂追加新決策，保留舊文歷史；文字改回舊版時也重新標註。未改動的舊決策可直接重用，不因本次使用不同模型而重新標註。`verified: true` 的人工確認紀錄不由批次標註覆蓋。

來源可能新增、刪除或修改文字時，開始或接續標註前，先比對最新 prepared 與既有標註決策。新 Id 與同 Id 改文列為待處理；已從 prepared 移除的 Id 不列入待標註，舊決策保留作歷史，由 `annotation_inspect.py` 統計。來源可提供可重建的待標註清單供批次標註使用，檔名與路徑由來源 README 記錄；不要求每個資料集都有 `annotation-pending.jsonl`。待標註清單不是標註決策。

標註完成後，以 `uv run python -m data.common.annotation_inspect <dataset>` 自檢格式、與 prepared 原文的對齊、Taxonomy fine 標籤、exclusive 互斥及 family／go 映射相容性。加上 `--record-id <Id>` 可按 Id 對照 prepared 原文與決策。任務端依來源 Id 連結 prepared 與決策，再合併、切分與訓練。

## 保存原則

- 原始資料存於各來源 `raw/`，保留來源原貌，不提交 Git。可由檔案網址取得的來源以 `source.json` 記錄網址與校驗碼；其他來源依其 README 記錄取得方式。
- 中間候選檔、待標註清單、獨立範圍分類檔與準備結果不提交 Git。情緒標註決策保存在來源任務的 `annotations.jsonl`，一般來源可提交 Git；PTT 的文章與推文語料以及標註決策不提交 Git，須另行備份。其餘未提交的資料需要跨環境保留時也須備份。
- 資料取得狀態與限制以[來源總表](text-source-acquisition-plan.md)為準。

個別來源的檔案安排與操作方法，見其來源目錄下的說明或程式。

## 規劃文件

- [文本收集範圍](text-collection-scope.md)：文本格式、文類、主題與保留切分原則。
- [文本資料來源總表](text-source-acquisition-plan.md)：唯一來源清單、取得狀態、適用任務與限制。
