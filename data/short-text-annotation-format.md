# 短文本紀錄與標註格式

短文本以來源的一筆原文為單位，使用 UTF-8 JSONL（每行一個 JSON 物件）。來源準備與情緒標註分開執行：兩階段共用 `text` 與 `source`，完成標註的紀錄才進入合併檔。

## 來源準備紀錄

各資料集從原始資料或 `structured/` 解析結果選取短文本，輸出至 `data/sources/<dataset>/prepared/short-text.jsonl`。同一文字只保留一筆，固定輸出順序並檢查重複文字與 ID。

```json
{
  "text": "這部電影很好看",
  "source": { "dataset": "example_dataset", "record_id": "0001" }
}
```

| 欄位               | 規則                                                           |
| ------------------ | -------------------------------------------------------------- |
| `text`             | 原始標註單位的文字（非空白字串），保留原貌，不依參考長度拆句。 |
| `source.dataset`   | `data/sources/` 下的資料集目錄名稱。                           |
| `source.record_id` | 可回查原始紀錄且在該資料集內唯一的字串。                       |

## 已標註紀錄

標註結果寫入 `data/sources/<dataset>/annotations/short-text.jsonl`。共用的[合併程式](common/merge_annotations.py)讀取各資料集的此檔案，合併輸出至 `data/annotations/short-text.jsonl`。不同模型的測試或候選結果應另存獨立檔案，不混入正式標註檔。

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

| 欄位               | 規則                                                                                                                                                                     |
| ------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `text`、`source`   | 與來源準備紀錄完全一致。                                                                                                                                                 |
| `labels`           | 非空、無重複的分類 `id` 陣列，依 `taxonomy_version` 定義判斷。`neutral` 與 `unknown` 必須各自單獨使用。                                                                  |
| `taxonomy_version` | 標註使用的分類識別名稱（如 `"fine"`）。                                                                                                                                  |
| `verified`         | 人工檢查並認可整組標籤後設為 `true`；LLM 標註一律為 `false`。                                                                                                            |
| `evidence`         | LLM 標註時必填（人類標註可選），直接指出各個已選標籤對應的原文片段與原因（或判為 `neutral`／`unknown` 的原因），不寫未選標籤的排除過程。人工改標時須同步修正或移除此欄。 |
| `labeler`          | 產生目前這組標籤的標註者資訊，格式見下表。                                                                                                                               |

### `labeler` 欄位

| 欄位        | 說明                                                                                |
| ----------- | ----------------------------------------------------------------------------------- |
| `kind`      | `"llm"` 或 `"human"`。                                                              |
| `model`     | 模型識別名稱；`kind` 為 `"human"` 時填 `null`。                                     |
| `reasoning` | 推理或思考設定（如 `"think=false"`、`"medium"`）；無特定設定或人工標註時填 `null`。 |

人工確認 AI 標註而未改動標籤時，保留原 `labeler` 並將 `verified` 設為 `true`。若人工修改了標籤，將 `labeler.kind` 改為 `"human"`（`model` 與 `reasoning` 設為 `null`）。
