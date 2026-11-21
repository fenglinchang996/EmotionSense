# 共用序列資料格式

文章、對話與短文本共用有序的文本單位序列。`record` 保存完整上下文，`unit` 是標註與預測的單位。本文件說明 prepared、LLM 候選標註與任務端 annotations 的分工。

## 保存單位

| `kind` | 一筆 record | 一個 unit |
| --- | --- | --- |
| `article` | 一篇完整文章 | 一句 |
| `dialogue` | 一段完整對話 | 一次發話，可以包含數句 |
| `short_text` | 原本一筆完整短文本 | 整筆文字，序列長度為 1 |

保留來源的句界、發話邊界與原順序，不把整筆標籤複製給拆出的句子。原來源若有不同標註單位，先確認切分方案與原標籤的對應方式。完整原文、段落與來源單位 ID 留在共用的 raw／structured 供回查。

來源目錄安排見[來源目錄規範](README.md#來源目錄結構與準備規範)。

prepared、候選與 annotations 均使用 UTF-8 JSONL，每行一個完整 record。下方展開的 JSON 僅供閱讀，實際物件占一行。

## structured 與 extracted

使用[共用語料準備流程](README.md#共用語料準備流程)的來源，在 structured 即採用下方 prepared 的核心欄位名稱與型別。原始標籤統一放入 `original_labels`，只轉換表示方式，不對應專案 taxonomy；尚未提供或推導說話者時，`speaker_id` 為 `null`。

structured 保留來源紀錄、順序與額外欄位，不進行紀錄去重。原始格式解析與對齊驗證由來源負責，文字邊界處理見各來源 README。尚未清理的空白文字可保留到 extract，由來源規則決定排除或報錯。

extracted 沿用相同核心欄位，保存來源清理與去重後的紀錄，仍可保留額外欄位。prepare 只選取下方定義的欄位並驗證，不改變保留紀錄的內容或順序。

## prepared.jsonl

每行保存一條完整序列與來源原始標籤，不含專案的標註決策。

| 欄位 | 規則 |
| --- | --- |
| `source.dataset` | 來源資料集名稱，非空字串。 |
| `source.record_id` | 來源內穩定、唯一且可回查的 record ID，非空字串。 |
| `kind` | `article`、`dialogue` 或 `short_text`。 |
| `units` | 非空陣列，陣列順序就是原文順序。 |
| `units[].text` | 該單位的完整文字，非空白字串。 |
| `units[].speaker_id` | 使用來源提供或依已確認的對話結構推導的字串 ID，否則為 `null`。ID 只需在 record 內區分人物；推導方式記錄於來源 README。 |
| `units[].original_labels` | 必填字串陣列，保存該單位的來源原始情緒標籤名稱，不轉成專案 taxonomy。單標籤也使用陣列；沒有來源標籤時為 `[]`，不代表 neutral。來源明確標示無情緒時保留原值，如 `["no emotion"]`。 |
| `source_split` | 固定存在。來源有適用的固定切分時填 `train`、`dev` 或 `test`，否則為 `null`。prepare 輸入省略此欄位時補為 `null`，來源 README 記錄切分單位。 |

不放 `unit_id`、`position` 或 `paragraph_id`。同樣文字出現在不同上下文或同一序列的不同位置時都保留，不以 unit 文字去重。

```jsonl
{"source":{"dataset":"example","record_id":"dialogue-001"},"kind":"dialogue","source_split":"train","units":[{"text":"我終於考過了，好開心！","speaker_id":null,"original_labels":[]},{"text":"謝謝你這段時間陪我準備。","speaker_id":null,"original_labels":[]}]}
```

## LLM 候選標註

每份 `annotation_runs/<run>/<batch>/candidate.jsonl` 保存一個整批驗收成功的結果。每筆包含模型讀到的 source、kind、有序的 text／speaker_id 快照，以及每個 unit 的情緒決策。模型不看來源的 original_labels；候選也不保存 original_labels 或 source_split。

| 欄位 | 規則 |
| --- | --- |
| `taxonomy_version` | 整筆標註使用的分類識別名稱，如 `fine`。 |
| `labeler` | 整筆標註的產生者，包含 kind、runner、model、reasoning。 |
| `verified` | 整筆標註是否已依專案標準覆核。只覆核部分 units 時仍為 false。 |
| `recorded_at` | 本批候選保存時間，同一批共用 UTC ISO 8601 字串，以 Z 結尾。 |
| `units[].llm_labels` | LLM 對該單位的情緒標籤。 |
| `units[].llm_evidence` | LLM 對該單位的判斷依據，可引用同段其他 units。 |

模型的 `response.json` 使用 `decisions` 與 `unit_index` 回傳精簡答案。驗收後，寫入候選時把 labels／evidence 放進對應 unit 的 llm_labels／llm_evidence，原文取自輸入，候選不另存 decisions。

候選的 `verified` 為 false。程式驗收會核對 record 與 unit 的順序、標籤組合和 evidence；通過驗收不等於人工覆核。

```json
{
  "source": {"dataset": "example", "record_id": "dialogue-001"},
  "kind": "dialogue",
  "units": [
    {"text": "我終於考過了，好開心！", "speaker_id": null, "llm_labels": ["joy"], "llm_evidence": "「好開心」表達通過考試的喜悅。"},
    {"text": "謝謝你這段時間陪我準備。", "speaker_id": null, "llm_labels": ["gratitude"], "llm_evidence": "感謝對方在準備考試期間的陪伴。"}
  ],
  "taxonomy_version": "fine",
  "labeler": {"kind": "llm", "runner": "codex", "model": "example-model", "reasoning": null},
  "verified": false,
  "recorded_at": "2026-11-02T00:00:00.000001Z"
}
```

## Run 與批次

每個 run 對應一組固定輸入和設定：

- Run 目錄：`run.json` 記錄 runner、模型、reasoning、taxonomy 版本、prepared 的 SHA-256、批次大小與有序批次清單。`taxonomy.json` 和 `annotation-rules.md` 保存此次使用的定義與規則。
- 批次輸入：`input.json` 保存該批完整 prepared records；`prompt.txt` 保存送給模型的指令、分類定義與對話。模型對每段對話獨立判斷所有 units。
- 批次輸出：`response.json` 是模型依 schema 回傳的答案，`events.jsonl` 是執行事件。只有整批驗收通過才將暫存檔替換為 `candidate.jsonl`；續跑據此辨識已完成的批次。

一次 run 的結果由該 run 的批次清單決定，不依時間跨 run 挑選候選。建立 run 與續跑方式見 [標註與整合流程](annotation/README.md#llm-標註)。

## annotations.jsonl

任務端讀取來源目錄的 `annotations.jsonl`，以 `units[].labels` 作為訓練答案，並保留完整上下文與來源切分。LLM 標註寫入各批次的候選檔，不產生或更新這份正式輸入。

[integrate.py](annotation/integrate.py) 負責產生正式輸入，模式由使用者明確選擇，操作見 [整合指令](annotation/README.md#整合正式標註)。

| 可用標註 | 最終 labels |
| --- | --- |
| 只有來源 | 來源標籤對應後的結果。缺少來源答案或全部對應為空時報錯，不補 neutral／unknown。 |
| 只有 LLM | 沿用 llm_labels，不需要來源對應檔。 |
| 兩者皆有 | 保留兩邊的實質情緒並去重，移除 neutral／unknown；若沒有實質情緒，使用 LLM 的 neutral／unknown。 |

指定 `--run` 時可加上 `--llm-only`，讓最終 labels 直接使用 llm_labels，即使有來源標籤也不合併。original_labels 仍保留供回查，此模式不讀取或驗證來源對應檔。

其餘模式有非空 original_labels 時才讀取來源的 `label_mapping.json`，檢查來源覆蓋與目標標籤是否屬於所選 taxonomy。最終標籤不得為空或違反互斥規則。LLM 模式要求目前 prepared 的 SHA-256 與 run 相同，並核對 source、kind、文字、說話者及順序，只整合已有候選檔的批次。對應檔可獨立調整後重新整合，不必重跑 LLM。

輸出保留 prepared 的欄位，每個 unit 加上 `labels`。缺少 original_labels 時補 `[]`。record 層的 `taxonomy_version` 記錄所用分類，`verified` 為 false。LLM 模式另保留 unit 的 `llm_labels`／`llm_evidence`，以及 record 的 `run_id`、`llm_labeler` 和候選原本的 `recorded_at`。純來源模式不產生 LLM 欄位，也不虛構原標註時間。

LLM 模式固定比較目前 `taxonomy/taxonomy-<run 版本>.jsonl` 與 run 保存的 taxonomy，要求完整 ID 集合相同，順序不影響結果；不一致時列出目前新增與缺少的 ID。若另傳 `--taxonomy-version`，版本名稱也必須與 run 一致。這項檢查只確認標籤集合，不比較定義文字或 exclusive；整合時的分類規則仍使用 run 副本。

整合先寫暫存檔，全部成功才替換 annotations。部分整合不以來源標籤補齊缺少的候選；再次整合時，輸出會隨已完成批次增加。

## 訓練邊界

- 訓練時依[分類對應](../taxonomy/taxonomy-map.md)轉換輸出，不改寫候選標註。
- prepared 保留完整序列。截斷、滑動視窗與 padding 由任務端處理。
- 資料切分以完整 record 及來源關聯群組處理，依[原文保留與切分原則](text-collection-scope.md#原文保留與切分原則)，不把同一篇文章或對話拆到不同切分。
- 模型輸入與架構見[模型與部署方向](../docs/target-definition.md#模型與部署方向)。original_labels、evidence、labeler 等標註資訊供回查，不作為情緒模型的文本輸入。
