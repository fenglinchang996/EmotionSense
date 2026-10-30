# 共用序列資料格式

文章、對話與短文本共用有序的文本單位序列。`record` 保存完整上下文，`unit` 是標註與預測的單位。本文件定義已確認的資料契約。現有工具使用[短文本資料格式](short-text-format.md)，序列管線尚未實作。

## 保存單位

| `kind` | 一筆 record | 一個 unit |
| --- | --- | --- |
| `article` | 一篇完整文章 | 一句 |
| `dialogue` | 一段完整對話 | 一次發話，可以包含數句 |
| `short_text` | 原本一筆完整短文本 | 整筆文字，序列長度為 1 |

保留來源的句界、發話邊界與原順序，不把整筆標籤複製給拆出的句子。原來源若有不同標註單位，先確認切分方案與原標籤的對應方式。完整原文、段落與來源單位 ID 留在共用的 `raw/`、`structured/` 供回查。

來源以 `<task>/prepared.jsonl` 保存準備結果、`<task>/annotations.jsonl` 保存決策，目錄安排依[來源目錄規範](README.md#來源目錄結構與準備規範)。既有短文本可在共用任務載入時轉成單一 unit，不要求先改寫來源檔案。

兩種檔案均使用 UTF-8 JSONL，每行一個 JSON 物件。下方 annotations 範例為方便閱讀展開顯示，實際保存時整個物件占一行。

## prepared.jsonl

每行保存一條完整序列，不含情緒標籤。

| 欄位 | 規則 |
| --- | --- |
| `source.dataset` | 來源資料集名稱，非空字串。 |
| `source.record_id` | 來源內穩定、唯一且可回查的 record ID，非空字串。 |
| `kind` | `article`、`dialogue` 或 `short_text`。 |
| `units` | 非空陣列，陣列順序就是原文順序。 |
| `units[].text` | 該單位的完整文字，非空白字串。 |
| `units[].speaker_id` | 來源有說話者資訊時填字串 ID，否則為 `null`。ID 只需在 record 內區分人物，不替文章虛構說話者。 |
| `source_split` | 選填。來源有適用的固定切分時填 `train`、`dev` 或 `test`，來源 README 記錄切分單位。 |

不放 `unit_id`、`position` 或 `paragraph_id`。單位以零起算的陣列 index 識別。同樣的文字出現在不同上下文或同一序列的不同位置時都保留，不以 unit 文字去重。

以下三行分別示範文章、對話與短文本：

```jsonl
{"source":{"dataset":"example","record_id":"article-001"},"kind":"article","units":[{"text":"終於完成了，我好開心！","speaker_id":null},{"text":"謝謝大家一路幫忙。","speaker_id":null}]}
{"source":{"dataset":"example","record_id":"dialogue-001"},"kind":"dialogue","source_split":"train","units":[{"text":"我好擔心明天會考不好。","speaker_id":"A"},{"text":"需要的話，我可以陪你複習。","speaker_id":"B"},{"text":"謝謝你。有你陪我，我放心多了。","speaker_id":"A"}]}
{"source":{"dataset":"example","record_id":"text-001"},"kind":"short_text","units":[{"text":"終於完成了！謝謝大家幫忙。","speaker_id":null}]}
```

## annotations.jsonl

每行保存標註時實際閱讀的完整序列快照與本次決策。快照使用 prepared 的 `source`、`kind`、`units`，不能只保存 index 和標籤，再事後補入最新 prepared 的文字。`source_split` 不寫入 annotations，合併時從 prepared 取得。

| 欄位 | 規則 |
| --- | --- |
| `taxonomy_version` | 本行所有決策依據的分類版本，專案重標使用 `fine`。 |
| `decisions` | 本次保存的完整單位決策，非空陣列，可只涵蓋部分 units。 |
| `decisions[].unit_index` | 零起算整數，指向同筆 `units`。不可為負數、超出範圍或在同一行重複。 |
| `decisions[].labels` | 該單位的標籤。 |
| `decisions[].verified` | 該單位是否已依專案標準覆核。 |
| `decisions[].evidence` | 該單位的判斷依據，可引用其他 units 的文字。 |
| `decisions[].labeler` | 該單位的標註者資訊。 |
| `recorded_at` | 本次保存時間，適用於本行所有 decisions。 |
| `change_reason` | 本次新增、修訂或確認的原因，適用於本行所有 decisions。 |

`labels`、`verified`、`evidence`、`labeler` 的內容要求及保存時間、修訂原因的語義沿用[標註決策欄位規則](README.md#共通標註欄位)。標註者與覆核狀態逐 unit 保存，允許不同人或模型分批處理同一 record。不同修訂原因分行保存。

以下標籤與模型名稱是格式示例：

```json
{
  "source": {"dataset": "example", "record_id": "article-001"},
  "kind": "article",
  "units": [
    {"text": "終於完成了，我好開心！", "speaker_id": null},
    {"text": "謝謝大家一路幫忙。", "speaker_id": null}
  ],
  "taxonomy_version": "fine",
  "decisions": [
    {
      "unit_index": 0,
      "labels": ["joy"],
      "verified": false,
      "evidence": "「我好開心」明確表達喜悅。",
      "labeler": {"kind": "llm", "model": "example-model", "reasoning": null}
    },
    {
      "unit_index": 1,
      "labels": ["gratitude"],
      "verified": false,
      "evidence": "感謝大家一路提供幫助。",
      "labeler": {"kind": "llm", "model": "example-model", "reasoning": null}
    }
  ],
  "recorded_at": "2026-10-30T08:00:00.000001Z",
  "change_reason": "首次標註"
}
```

## 標註與整筆重標

標註時讀取完整 record，再依[分類判讀原則](../taxonomy/taxonomy-fine.md#標註原則)逐 unit 判斷。分類定義以 [`taxonomy-fine.md`](../taxonomy/taxonomy-fine.md) 為準，訓練前才套用[訓練映射](../taxonomy/taxonomy-map.md)。

**同一 record 內，只要任一 unit 變動，就重新標註整筆 record。** 不論只改一個字或只修錯字，都不自動沿用其他 units 的舊標籤，也不因舊決策已覆核而略過。新增、刪除、重排、重新切句或變更說話者資訊同樣適用。

處理順序如下：

1. 保留舊 annotations 與舊快照，不覆寫歷史。
2. 將整筆 record 列為待重新標註，提供新舊差異及更新後的完整序列。
3. 重新閱讀全文並逐 unit 標註，保存新快照與完整決策，即使答案與舊版相同也重新記錄。
4. 合併只採用符合目前完整快照的決策，不按相似文字或相同 index 搬用舊標籤。

完整快照比對包含 `kind`、所有 units 的文字、說話者及順序。文字精確比對，不忽略空白或標點；`source_split` 的調整不屬上下文變動。

可以分批完成整筆重標，每批仍保存完整快照。缺少決策的 unit 是未標註，不是 `neutral`，也不填空標籤或全零 target。新版本只完成部分標註時，未標單位仍可提供上下文，但不計算其 loss，不能用舊版決策補齊。

同一來源、同一完整快照與同一分類版本下，逐 `unit_index` 選取最新決策，時間選取方式沿用[決策歷史規則](README.md#決策歷史與保存規則)。某行未包含的 unit 不代表刪除先前同快照的決策。上下文變動的待重標判斷以本節為準，不套用短文本的同文重用規則。

## 原標籤與訓練邊界

- 原資料集標籤保留在來源 `raw/`、`structured/` 並維持原單位對齊。建立原標籤基準時，依來源分類版本匯入正式 decisions，不改名冒充 `fine`，也不覆蓋專案標註。
- 訓練明確選擇分類版本與映射。原標籤基準與 fine 模型使用對齊的文本及切分，分別評估，不把不同分類的分數直接視為同一任務結果。
- prepared 保留完整序列。截斷、滑動視窗與 padding 由任務端處理，並記錄模型實際看到的上下文範圍。
- 資料切分以完整 record 及來源關聯群組處理，依[原文保留與切分原則](text-collection-scope.md#原文保留與切分原則)，不把同一篇文章或對話拆到不同切分。
- 模型讀取哪些欄位及共用架構見[模型與部署方向](../docs/target-definition.md#模型與部署方向)。`kind` 與來源資訊仍供抽樣、追溯及分組評估使用。
