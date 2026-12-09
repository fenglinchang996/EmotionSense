# 共用序列資料格式

文章、對話與短文本統一表示為有序的文本單位序列：`record` 保存完整上下文，`unit` 則是標註與預測的最小單位。本文件定義 `prepared.jsonl`、LLM 候選標註與 `annotations.jsonl` 的欄位契約。

## 保存單位

| `kind` | 一筆 record | 一個 unit |
| --- | --- | --- |
| `article` | 一篇完整文章 | 一句 |
| `dialogue` | 一段完整對話 | 一次發話（可含數句） |
| `short_text` | 一則完整短文本 | 整筆文字（長度固定為 1） |

處理語料時維持來源原有的句界、發話邊界與順序，完整原文與來源額外欄位留在 `raw/` 與 `structured/` 供回查。目錄配置見[來源目錄規範](README.md#來源目錄結構與準備規範)。

`prepared.jsonl`、候選檔與 `annotations.jsonl` 皆採用 UTF-8 JSONL，每行一筆完整 record（下方展開的 JSON 僅方便閱讀）。

## structured 與 extracted

- **`structured/`**：保存解析後的完整來源紀錄與額外欄位，維持原順序、不去重。使用[共用準備流程](README.md#共用語料準備流程)的來源可在這一步就建立核心欄位（原始標籤放 `original_labels`，尚無說話者資訊時 `speaker_id` 填 `null`）。
- **`extracted.jsonl`**：在相同欄位結構上執行來源清理、空文字過濾、說話者推導與去重，仍可保留來源額外欄位。
- **`prepared.jsonl`**：只篩出下方定義的標準欄位並做格式驗證，內容與順序與 `extracted.jsonl` 一致。

## prepared.jsonl

每行保存一筆完整序列與來源原始標籤，不含專案的標註結果。

| 欄位 | 規則 |
| --- | --- |
| `source.dataset` | 來源資料集名稱（非空字串）。 |
| `source.record_id` | 來源內穩定、唯一且可回查的 record ID（非空字串）。 |
| `kind` | `article`、`dialogue` 或 `short_text`。 |
| `units` | 非空陣列，順序即原文順序。 |
| `units[].text` | 該單位的完整文字（非空白字串）。 |
| `units[].speaker_id` | 來源提供或依對話結構推導的說話者字串 ID，無則填 `null`（只需在同一 record 內區分人物，推導方式記在來源 README）。 |
| `units[].original_labels` | 來源原始情緒標籤的字串陣列（原名保留，不先轉成專案 taxonomy）。無來源標籤時填 `[]`；來源明確標示無情緒時保留原值，例如 `["no emotion"]`。 |
| `source_split` | 來源提供固定切分時填 `train`、`dev` 或 `test`，無則填 `null`（輸入省略時自動補 `null`）。 |

不額外加 `unit_id`、`position` 或 `paragraph_id`。相同文字出現在不同上下文或同一序列的不同位置都會保留，不做 unit 層級去重。

```jsonl
{"source":{"dataset":"example","record_id":"dialogue-001"},"kind":"dialogue","source_split":"train","units":[{"text":"我終於考過了，好開心！","speaker_id":null,"original_labels":[]},{"text":"謝謝你這段時間陪我準備。","speaker_id":null,"original_labels":[]}]}
```

## LLM 候選標註

每個驗收通過的批次會寫入 `annotation_runs/<run>/<batch>/candidate.jsonl`。檔案保存模型實際讀到的 `source`、`kind`、`text`、`speaker_id` 快照與每個 unit 的判斷結果；為避免模型受來源影響，標註時不傳入 `original_labels`，候選檔也不保存 `original_labels` 與 `source_split`。

| 欄位 | 規則 |
| --- | --- |
| `taxonomy_version` | 使用的分類識別名稱，例如 `fine`。 |
| `labeler` | 標註者資訊，包含 `kind`、`runner`、`model`、`reasoning`。 |
| `verified` | 整筆紀錄是否已完成人工覆核；自動驗收後的候選預設為 `false`。 |
| `recorded_at` | 本批候選的 UTC ISO 8601 時間字串（以 `Z` 結尾）。 |
| `units[].llm_labels` | LLM 為該單位選擇的情緒標籤。 |
| `units[].llm_evidence` | LLM 的判斷依據，可引用同筆其他 units。 |

模型回傳的 `response.json` 以精簡的 `decisions` 與 `unit_index` 記錄答案；程式核對 record／unit 順序、標籤合法性與 evidence 通過後，才將結果合併原文寫入 `candidate.jsonl`。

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

每個 run 鎖定一組固定的輸入與設定，續跑與整合都以該 run 的批次清單為準（操作方式見[LLM 標註](annotation/README.md#llm-標註)）：

- **Run 目錄**：`run.json` 記錄 runner、模型、reasoning、taxonomy 版本、`prepared.jsonl` 的 SHA-256、批次大小與批次清單；另保存本次快照 `taxonomy.json` 以及四份標註原則檔（`annotation-rules.md` 與文章／對話／短文本三份專屬規則）。
- **批次輸入**：`input.json` 保存該批完整的 prepared records；`prompt.txt` 保存實際送給模型的指令、分類定義、標註原則與文本。
- **批次輸出**：`response.json` 為模型回傳的結構化答案，`events.jsonl` 為執行紀錄。整批驗收通過後才會原子寫入 `candidate.jsonl`，續跑依此判斷已完成批次。

## annotations.jsonl

任務端訓練與評估讀取各來源的 `annotations.jsonl`，以 `units[].labels` 作為標註結果。這份檔案由 [integrate.py](annotation/integrate.py) 依選定模式產生（指令見[整合正式標註](annotation/README.md#整合正式標註)）：

| 模式／可用來源 | 最終 `labels` 規則 |
| --- | --- |
| 純來源（`--source-only`） | 套用來源 `label_mapping.json` 轉換；缺少原標籤或全數對應為空時報錯。 |
| 純 LLM（`--llm-only` 或無原標籤） | 直接採用 `llm_labels`，不讀取來源對應檔。 |
| 來源＋LLM 合併（`--run`） | 聯集兩邊的實質情緒並剔除 `neutral`／`unknown`；若無實質情緒則沿用 LLM 的 `neutral`／`unknown`。 |

整合時的驗證與輸出規則：

- **來源對應檔**：除了 `--llm-only` 之外，遇到非空的 `original_labels` 會載入來源的 `label_mapping.json`，驗證來源覆蓋完整且目標標籤屬於所選 taxonomy。調整對應檔後直接重跑整合即可，不必重跑 LLM。
- **一致性檢查**：LLM 模式會核對目前的 `prepared.jsonl` 雜湊與 run 紀錄一致，並檢查 `source`、`kind`、文字、說話者與順序；同時核對現行 `taxonomy/taxonomy-<版本>.jsonl` 的標籤 ID 集合與 run 副本一致（整合時實際規則以 run 副本為準）。
- **輸出欄位**：保留 `prepared.jsonl` 所有欄位並補上 `units[].labels`、`taxonomy_version` 與 `verified`（預設 `false`）；LLM 模式另保留 `llm_labels`、`llm_evidence`、`run_id`、`llm_labeler` 與 `recorded_at`。
- **部分整合與寫入**：LLM 模式只整合已有 `candidate.jsonl` 的批次，先寫入暫存檔並通過所有檢查後，再替換正式的 `annotations.jsonl`。

## 訓練邊界

- 訓練時依[分類對應](../taxonomy/taxonomy-map.md)轉換輸出粒度，保留完整的 `annotations.jsonl` 與候選紀錄。
- `prepared.jsonl` 與 `annotations.jsonl` 保留完整序列；截斷、滑動視窗與 padding 由任務端處理。
- 資料切分以完整 record 及來源關聯群組為單位（見[原文保留與切分原則](text-collection-scope.md#原文保留與切分原則)），同一篇文章或對話不會拆散到不同切分。
- `original_labels`、`llm_evidence`、`llm_labeler` 等欄位僅供回查，不送入情緒分類模型；模型設計見[模型與部署方向](../docs/target-definition.md#模型與部署方向)。
