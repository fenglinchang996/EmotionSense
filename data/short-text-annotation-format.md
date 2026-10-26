# 短文本紀錄與標註格式

短文本以來源的一筆原文為單位，使用 UTF-8 JSONL：每行一個 JSON 物件。來源準備與情緒標註分開執行；兩階段共用 `text` 和 `source`，但只有完成標註的紀錄可以進入合併檔。

## 來源準備紀錄

各資料集自行從原始資料或既有的 `structured/` 解析結果選取短文本，輸出到 `data/sources/<dataset>/prepared/short-text.jsonl`。`prepared/` 是短文本標註任務的可重建輸入；`structured/` 仍只用於來源本身的結構整理，例如把爬取的 HTML 解析成逐篇 JSON。待標註紀錄不填空的標註欄位。

```json
{
  "text": "這部電影很好看",
  "source": { "dataset": "example_dataset", "record_id": "0001" }
}
```

| 欄位               | 規則                                                         |
| ------------------ | ------------------------------------------------------------ |
| `text`             | 原始標註單位的文字；保留內容，不依參考長度拆句。不得為空白。 |
| `source.dataset`   | `data/sources/` 下的資料集目錄名稱。                         |
| `source.record_id` | 由來源程式決定、可回查原始紀錄且在該資料集內唯一的字串。     |

同一文字只保留一筆。來源程式應固定輸出順序，檢查重複文字與 ID；不把來源原有的情緒標籤或分數當成新標註答案。原始檔仍保留在來源目錄，無須統一格式。

## 已標註紀錄

完成標註後寫入 `data/sources/<dataset>/annotations/short-text.jsonl`。共用的[合併程式](common/merge_annotations.py)只讀取此檔，輸出 `data/annotations/short-text.jsonl`。不同模型的候選結果應另存獨立檔案，不能混入現行標註檔。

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
    "tool": "ollama",
    "model": "example-model",
    "reasoning": "think=false",
    "instruction_version": "short-text-ollama-v1"
  }
}
```

| 欄位               | 規則                                                                                                                                                          |
| ------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `text`、`source`   | 與來源準備紀錄完全一致。                                                                                                                                      |
| `labels`           | 非空、無重複的分類 `id` 陣列；依 `taxonomy_version` 對應的分類定義判斷。`neutral`、`unknown` 各自單獨使用；尚未標註不能用 `[]`、`neutral` 或 `unknown` 代替。 |
| `taxonomy_version` | 本次標註所用的分類版本；不由來源準備階段決定。                                                                                                                |
| `verified`         | 只有人類檢查並認可整組標籤後才設為 `true`；LLM 建議一律為 `false`。                                                                                           |
| `evidence`         | 可選；LLM 標註時必填，簡短指出原文線索或判為 `neutral`／`unknown` 的原因。若人類改標，須同步修正或移除此欄。                                                  |
| `labeler`          | 產生**目前這組標籤**者的資訊，格式見下節。                                                                                                                    |

### `labeler`

`labeler` 必填，內含以下五個欄位；未知值用 `null`，不要推測。`reasoning` 記錄標註介面的原始設定，例如 `think=false` 或 `high`，不表示不同模型的設定可直接比較。

| 欄位                  | 說明                                                                                                                         |
| --------------------- | ---------------------------------------------------------------------------------------------------------------------------- |
| `kind`                | `llm` 或 `human`。                                                                                                           |
| `tool`                | 使用的介面，例如 `codex`、`ollama`；人類直接標註時可為 `null`。                                                              |
| `model`               | 可確認的模型識別名稱；人類或無法回溯的舊標註為 `null`。                                                                      |
| `reasoning`           | 可確認的推理設定；未記錄時為 `null`。                                                                                        |
| `instruction_version` | 本次使用的版本化提示或標註指引名稱，例如 `short-text-ollama-v1`；舊標註無法回溯時為 `null`。與 `taxonomy_version` 分開記錄。 |

人類只確認 AI 標籤而未改動時，保留原 `labeler` 並將 `verified` 設為 `true`。若人類改動標籤，將 `labeler` 改為 `kind: human`，並在獨立候選檔保留原 AI 結果供比較。`labeler`、`evidence` 和 `verified` 都不是模型訓練的文字輸入；比較不同 LLM 時，還須核對分類版本、原文、提示與人類修改狀態。

## 標註指引版本

每個 `instruction_version` 對應 `data/annotation-instructions/` 下的同名檔案。版本檔一旦用於標註就保留原內容；修改判斷規則或模型提示時新增下一版。模型比較須同時核對 `instruction_version` 與 `taxonomy_version`，不能只看模型名稱。

- [`short-text-codex-v1`](annotation-instructions/short-text-codex-v1.md)：Codex v1 直接標註指引；是否採用須在每次標註任務開始前確認。
- [`short-text-ollama-v1`](annotation-instructions/short-text-ollama-v1.txt)：共用 Ollama 提示範本；執行時插入指定分類版本的定義。
