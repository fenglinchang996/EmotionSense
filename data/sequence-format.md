# 共用序列資料格式

文章、對話與短文本共用有序的文本單位序列。`record` 保存完整上下文，`unit` 是標註與預測的單位。本文件定義 prepared、候選標註與整合後 annotations 的欄位及對齊規則。

## 保存單位

| `kind` | 一筆 record | 一個 unit |
| --- | --- | --- |
| `article` | 一篇完整文章 | 一句 |
| `dialogue` | 一段完整對話 | 一次發話，可以包含數句 |
| `short_text` | 原本一筆完整短文本 | 整筆文字，序列長度為 1 |

保留來源的句界、發話邊界與原順序，不把整筆標籤複製給拆出的句子。原來源若有不同標註單位，先確認切分方案與原標籤的對應方式。完整原文、段落與來源單位 ID 留在共用的 raw／structured 供回查。

來源目錄安排見[來源目錄規範](README.md#來源目錄結構與準備規範)。既有短文本沿用[短文本格式](short-text-format.md)，可在共用任務載入時轉成單一 unit。

三種檔案均使用 UTF-8 JSONL，每行一個完整 record。下方展開的 JSON 僅供閱讀，實際物件占一行。

## prepared.jsonl

每行保存一條完整序列與來源原始標籤，不含專案的標註決策。

| 欄位 | 規則 |
| --- | --- |
| `source.dataset` | 來源資料集名稱，非空字串。 |
| `source.record_id` | 來源內穩定、唯一且可回查的 record ID，非空字串。 |
| `kind` | `article`、`dialogue` 或 `short_text`。 |
| `units` | 非空陣列，陣列順序就是原文順序。 |
| `units[].text` | 該單位的完整文字，非空白字串。 |
| `units[].speaker_id` | 來源有說話者資訊時填字串 ID，否則為 `null`。ID 只需在 record 內區分人物，不虛構說話者。 |
| `units[].original_labels` | 必填字串陣列，保存該單位的來源原始情緒標籤名稱，不轉成專案 taxonomy。單標籤也使用陣列；沒有來源標籤時為 `[]`，不代表 neutral。來源明確標示無情緒時保留原值，如 `["no emotion"]`。 |
| `source_split` | 選填。來源有適用的固定切分時填 `train`、`dev` 或 `test`，來源 README 記錄切分單位。 |

不放 `unit_id`、`position` 或 `paragraph_id`。同樣文字出現在不同上下文或同一序列的不同位置時都保留，不以 unit 文字去重。

```jsonl
{"source":{"dataset":"example","record_id":"dialogue-001"},"kind":"dialogue","source_split":"train","units":[{"text":"我終於考過了，好開心！","speaker_id":null,"original_labels":[]},{"text":"謝謝你這段時間陪我準備。","speaker_id":null,"original_labels":[]}]}
```

## annotations_candidate 批次

每個檔案保存一批已完成的候選標註，可以包含多筆 record。每筆包含標註時實際閱讀的 source、kind 與完整文本快照，以及全部 units 的決策。快照的每個 unit 只保存 text、speaker_id；候選不保存 original_labels 或 source_split。修訂時新增完整 record，不覆寫舊批次，不保存部分 unit 標註。

| 欄位 | 規則 |
| --- | --- |
| `taxonomy_version` | 整筆標註使用的分類識別名稱，如 `fine`。 |
| `labeler` | 整筆標註的產生者，包含 kind、model、reasoning。 |
| `verified` | 整筆標註是否已依專案標準覆核。只覆核部分 units 時仍為 false。 |
| `recorded_at` | 本筆標註保存時間，必填 UTC ISO 8601 字串，以 Z 結尾。 |
| `change_reason` | 本次新增、修訂或確認的原因，必填非空字串。 |
| `decisions` | 完整決策陣列，必須涵蓋全部 units。 |
| `decisions[].unit_index` | 零起算整數，不可重複、缺號或超出 units 範圍。 |
| `decisions[].labels` | 該單位的情緒標籤。 |
| `decisions[].evidence` | 該單位的判斷依據，可引用其他 units。LLM 必填，人工可省略。 |

標籤、標註者及覆核語義沿用[共通標註欄位](README.md#共通標註欄位)。`候選` 表示尚待整合，不等同尚未人工覆核。

```json
{
  "source": {"dataset": "example", "record_id": "dialogue-001"},
  "kind": "dialogue",
  "units": [
    {"text": "我終於考過了，好開心！", "speaker_id": null},
    {"text": "謝謝你這段時間陪我準備。", "speaker_id": null}
  ],
  "taxonomy_version": "fine",
  "labeler": {"kind": "llm", "model": "example-model", "reasoning": null},
  "verified": false,
  "recorded_at": "2026-11-02T00:00:00.000001Z",
  "change_reason": "首次標註",
  "decisions": [
    {"unit_index": 0, "labels": ["joy"], "evidence": "「好開心」表達通過考試的喜悅。"},
    {"unit_index": 1, "labels": ["gratitude"], "evidence": "感謝對方在準備考試期間的陪伴。"}
  ]
}
```

## 快照對齊與標註沿用

整合時指定一組 taxonomy_version 與完整 labeler（kind、model、reasoning）。候選缺少必要資訊就報錯，資訊完整但條件不同的候選略過。

以目前 prepared 為範圍，限定同一 source.dataset、source.record_id，比對 kind、所有 units 的文字、speaker_id 與順序。文字精確比對，不忽略空白或標點。source_split 與 original_labels 不參與文本快照比對，整合時從 prepared 取得。來源原標籤變動時須重新執行來源匯入，依新的原標籤產生決策；不因文本快照相同而省略標籤轉換。

相同完整快照及指定分類、標註者下，選 recorded_at 最新的一筆完整候選，不逐 unit 拼接。相同時間卻有不同決策或覆核狀態時報錯，不依檔名、檔案修改時間或讀取順序決定。

| 目前內容與候選歷史 | 處理方式 |
| --- | --- |
| A 改成 B，沒有符合條件的 B 標註 | 整合報錯，須標註完整 B。 |
| A 改成 B，已有符合條件的完整 B | 使用 B 的最新候選。 |
| A → B → A，已有符合條件的完整 A | 沿用 A 的最新候選，不因中間變動而重標。 |
| 缺少任一 unit 的決策 | 候選不完整，報錯，不從其他批次補齊。 |

修字、新增、刪除、重排、重新切句或變更說話者資訊，都需要完整快照重新對齊。單純沿用不新增標註事件，也不修改原時間或覆核狀態。

## annotations.jsonl

整合結果每行對應一筆 prepared。source、kind、source_split、文本與順序來自 prepared，標註中繼資料與全部決策來自所選的一筆候選。

- taxonomy_version、labeler、verified、recorded_at、change_reason 保留在 record 層級。
- labels 與 evidence 直接併入對應 unit，不再保存 decisions 或 unit_index。
- original_labels 從 prepared 保留，供回查與比較來源答案；專案標註使用 labels。
- 同一份輸出的 taxonomy_version 與 labeler 必須一致。verified 可以逐 record 不同。
- recorded_at 是原標註時間，不是整合時間。evidence 與 change_reason 持續保留供回查。
- 結果可重新產生，不手動修改。任務端直接合併各來源的整合結果，不再解析候選歷史或對齊 prepared。

```json
{
  "source": {"dataset": "example", "record_id": "dialogue-001"},
  "kind": "dialogue",
  "source_split": "train",
  "taxonomy_version": "fine",
  "labeler": {"kind": "llm", "model": "example-model", "reasoning": null},
  "verified": false,
  "recorded_at": "2026-11-02T00:00:00.000001Z",
  "change_reason": "首次標註",
  "units": [
    {"text": "我終於考過了，好開心！", "speaker_id": null, "original_labels": [], "labels": ["joy"], "evidence": "「好開心」表達通過考試的喜悅。"},
    {"text": "謝謝你這段時間陪我準備。", "speaker_id": null, "original_labels": [], "labels": ["gratitude"], "evidence": "感謝對方在準備考試期間的陪伴。"}
  ]
}
```

## 原標籤與訓練邊界

- 來源匯入程式讀取 prepared 的 original_labels，依確認的對照產生 fine 候選，記錄來源標註者與轉換原因，verified 為 false，不表示已逐筆符合 fine 定義。對照規則由來源 README 負責。
- LLM 獨立標註的文本輸入只取 text、speaker_id 與順序，不提供 original_labels。
- 訓練時依[訓練映射](../taxonomy/taxonomy-map.md)轉換輸出，不改寫候選標註。
- prepared 保留完整序列。截斷、滑動視窗與 padding 由任務端處理。
- 資料切分以完整 record 及來源關聯群組處理，依[原文保留與切分原則](text-collection-scope.md#原文保留與切分原則)，不把同一篇文章或對話拆到不同切分。
- 模型輸入與架構見[模型與部署方向](../docs/target-definition.md#模型與部署方向)。original_labels、evidence、labeler 等標註資訊供回查，不作為情緒模型的文本輸入。
