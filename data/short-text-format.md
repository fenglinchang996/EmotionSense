# 短文本資料格式

本文件定義現有短文本工具使用的 prepared 與 annotations 格式。每筆短文本以完整文字為標註單位，可以包含數句，不依參考長度拆句。文章與對話逐單位標註使用[共用序列資料格式](sequence-format.md)。

兩種檔案均使用 UTF-8 JSONL，每行一個 JSON 物件。以下範例為方便閱讀展開顯示，實際保存時整個物件占一行。目錄與操作見[資料處理流程](README.md#處理流程)。

## prepared.jsonl

存於 `data/sources/<dataset>/short_text/prepared.jsonl`，只含文字與來源資訊。

```json
{
  "text": "這部電影很好看",
  "source": {"dataset": "example_dataset", "record_id": "0001"},
  "source_split": "train"
}
```

| 欄位 | 規則 |
| --- | --- |
| `text` | 原始單位的完整文字，非空白字串。過濾不可解碼的亂碼，同一來源的 prepared 內相同文字只保留一筆。 |
| `source.dataset` | 來源資料集名稱，非空字串。 |
| `source.record_id` | 來源內穩定、唯一且可回查原始資料的字串 ID。候選檔可保留重複文字的不同來源 ID。 |
| `source_split` | 選填。來源有適用的固定切分時，每筆填 `train`、`dev` 或 `test`，將 `validation` 等名稱統一為 `dev`；沒有可用切分時，整個來源省略。來源 README 記錄是否沿用及其切分單位。 |

## annotations.jsonl

存於同來源的 `short_text/annotations.jsonl`。每行包含標註時實際閱讀的 `text`、`source` 與一筆完整決策，不寫入 `source_split`，合併時從目前 prepared 取得。

```json
{
  "text": "這部電影很好看",
  "source": {"dataset": "example_dataset", "record_id": "0001"},
  "labels": ["approval"],
  "taxonomy_version": "fine",
  "verified": false,
  "evidence": "「很好看」是說話者對電影的肯定評價。",
  "labeler": {"kind": "llm", "model": "example-model", "reasoning": "think=false"},
  "recorded_at": "2026-10-30T08:00:00.000001Z",
  "change_reason": "首次標註"
}
```

決策欄位的內容要求見[共通標註欄位](README.md#共通標註欄位)。時間由保存工具產生，範例中的模型名稱與設定僅供展示。

## 文字對齊與沿用

以 **`source.dataset + source.record_id + text + taxonomy_version`** 對齊決策歷史。文字必須完全一致，不做空白或標點正規化。同組有多筆時依[最新決策選取規則](README.md#決策歷史與保存規則)處理。

同一 ID 的不同文字各有歷史。文字改動後須標註目前文字，不能搬用另一版本的答案；文字 A → B → A 時可沿用 A 的決策。不同分類版本不互相沿用，即使 labeler 相同也要重新標註。已從 prepared 移除的 ID 保留歷史，但不列入待標註或訓練。

呼叫 LLM 前，以本次預定的完整 `labeler`（kind、model、reasoning）與同組最新決策比較：

| 情況 | 處理 |
| --- | --- |
| 沒有相同文字與分類版本的決策 | 需要標註。 |
| 最新決策已人工確認 | 自動選取略過；修改須走人工確認的修訂流程。 |
| 最新決策的 labeler 相同 | 略過，不呼叫 LLM。 |
| 最新決策的 labeler 不同 | 列入重標。 |
| 相同 labeler，但明確要求重跑 | 使用 `--force`，只重標尚未人工確認的決策。 |

變更提示詞或標註規則而 labeler 未變時，須明確強制重標並記錄修訂原因。只補標、不比較 labeler 時，僅選取沒有目前文字決策的紀錄。選取工具與批次管理方式見[待標註清單](README.md#待標註清單)。
