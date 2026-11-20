# DailyDialog

英文日常對話來源，資料介紹見[原始論文](https://aclanthology.org/I17-1099/)，適配性與使用限制見[來源總表](../../text-source-acquisition-plan.md)。

## 取得方式

使用 [diixo/daily-dialogs-dataset](https://github.com/diixo/daily-dialogs-dataset) 的第三方 GitHub 鏡像，下載網址固定到 Git commit。版本與預期 SHA-256 以 [source.json](source.json) 為準，校驗碼依據 [Hugging Face datasets 2.0.0 的原始下載紀錄](https://github.com/huggingface/datasets/blob/2.0.0/datasets/daily_dialog/dataset_infos.json)。

在專案根目錄執行下載與驗證，再解開外層及三個切分壓縮檔。外層使用 macOS 的 `tar`（bsdtar）移除壓縮包的第一層目錄：

```bash
uv run python -m data.common.download dailydialog
tar -xf data/sources/dailydialog/raw/ijcnlp_dailydialog.zip -C data/sources/dailydialog/raw --strip-components 1 --exclude .DS_Store
uv run python -m zipfile -e data/sources/dailydialog/raw/train.zip data/sources/dailydialog/raw
uv run python -m zipfile -e data/sources/dailydialog/raw/validation.zip data/sources/dailydialog/raw
uv run python -m zipfile -e data/sources/dailydialog/raw/test.zip data/sources/dailydialog/raw
```

## 原始檔案

`raw/ijcnlp_dailydialog.zip` 保留下載的壓縮包，解壓內容直接放在 `raw/` 下：

| 檔案                                      | 內容                                        |
| ----------------------------------------- | ------------------------------------------- |
| `dialogues_text.txt`                      | 全量對話，一行一段，發話以 `__eou__` 分隔。 |
| `dialogues_emotion.txt`                   | 逐發話情緒標籤，按行對應全量對話。          |
| `dialogues_act.txt`                       | 逐發話對話行為標籤，按行對應全量對話。      |
| `dialogues_topic.txt`                     | 逐段對話主題，按行對應全量對話。            |
| `readme.txt`                              | 來源檔案與標籤代碼說明，保留原貌。          |
| `train.zip`、`validation.zip`、`test.zip` | 原始切分壓縮檔，與解壓結果一併保留。        |
| `<split>/dialogues_<split>.txt`           | 該切分的對話。                              |
| `<split>/dialogues_emotion_<split>.txt`   | 該切分的逐發話情緒標籤。                    |
| `<split>/dialogues_act_<split>.txt`       | 該切分的逐發話對話行為標籤。                |

全量檔與切分檔是同一資料集的不同組織方式，不串接成兩份語料。主題檔只在全量目錄提供，不能按切分行號直接對齊。

切分沿用作者提供的版本。[原始論文第 4.1 節](https://aclanthology.org/I17-1099.pdf#page=5)明確記載作者將對話隨機分為 training／validation／test，筆數與下方驗收表一致；壓縮包內的 `readme.txt` 也列出三個切分 ZIP。

## structured 整合

在專案根目錄執行：

```bash
uv run python -m data.sources.dailydialog.structure
```

[`structure.py`](structure.py) 只讀取三個切分各自的文字、emotion 與 act 檔，產出 `structured/train.jsonl`、`structured/validation.jsonl`、`structured/test.jsonl`。不讀全量檔或 topic。每行一段對話，以下為 train 第 22 行的展開範例：

```json
{
  "source": {"dataset": "dailydialog", "record_id": "train-000022"},
  "kind": "dialogue",
  "source_split": "train",
  "units": [
    {
      "text": "How do you like the pizza here ?",
      "speaker_id": null,
      "original_labels": ["happiness"],
      "act": "question"
    },
    {
      "text": "Perfect . It really hits the spot .",
      "speaker_id": null,
      "original_labels": ["happiness"],
      "act": "inform"
    }
  ]
}
```

- `source.record_id` 使用原始切分名稱與從 1 起算、補六位的原始行號。保留 `validation` 名稱，紀錄不重新編號。
- `units` 按 `__eou__` 分隔並保持原順序，移除最後分隔符後的空白尾項，再以 `str.strip()` 移除每個發話的前後空白。內部空白、標點、拼字與大小寫全部保留。
- emotion 與 act 依原始代碼一對一轉為來源英文名稱，對照定義集中在程式的 `EMOTIONS`、`ACTS`。情緒名稱放入 `original_labels` 陣列，act 保留為額外欄位。這不是 fine 映射，`no emotion` 與 `happiness` 不改名為 `neutral` 或 `joy`。
- 核心欄位採用[共用中間格式](../../sequence-format.md#structured-與-extracted)，`kind` 固定為 `dialogue`。`source_split` 將 `validation` 寫為 `dev`，其餘沿用原始切分名稱。`speaker_id` 先填 `null`，不放 topic。
- 不篩選或去重。相同對話出現在不同位置、切分，或有不同原標籤時，各自保留。

程式先驗證三個切分，再寫入結果。檔案缺漏、空檔、行數或逐發話標籤數量不一致、空白發話、結尾分隔符異常、未知標籤代碼都會報錯，不截斷或自動修復。通過後逐檔原子替換；內容相同時不重寫。structured 可由 raw 重建，不手動維護。

## 擷取（extract）

在專案根目錄執行：

```bash
uv run python -m data.sources.dailydialog.extract
```

[`extract.py`](extract.py) 依 `test → validation → train` 讀取 structured，每份檔案按原始行序處理，合併輸出 `extracted.jsonl`。

- 先處理單筆內的完整重複區塊：整筆由至少兩句的相同區塊重複組成時，只保留第一個區塊及其標籤。
- 再以處理後所有 `unit.text` 按順序組成的 tuple 做跨紀錄去重。只有發話數量、邊界、順序與文字全部相同，才視為重複。
- 第一次遇到的對話保留，後續重複的跳過。同切分自然保留原始行號最小者。
- 保留該筆的 ID 與完整 original_labels／act，即使其他副本標籤不同也不改寫、不合併、不清空。
- 不以單一發話去重，不再清洗文字，不依長度或情緒篩選。structured 保留所有副本供回查。

來源的 `clean_record` 負責重複區塊縮減，並依雙人輪替結構，對縮減後的 units 從第一句起交替填入 `speaker_id: "A"`、`"B"`。代號僅適用於該筆對話，是依順序推導，非來源提供的身分標註。其餘欄位沿用 structured，包含額外的 `act`。

後續 prepared／annotations 的欄位及原標籤使用邊界見[共用序列格式](../../sequence-format.md)。

檔案讀寫、以 `text_sequence_key` 去重及輸出統計由[共用擷取流程](../../README.md#共用語料準備流程)負責。

## 準備（prepare）

完成 extract 後，在專案根目錄執行：

```bash
uv run python -m data.sources.dailydialog.prepare
```

[`prepare.py`](prepare.py) 呼叫[共用準備流程](../../README.md#共用語料準備流程)讀取 `extracted.jsonl`，選取並驗證標準欄位，不保留 `act`，覆寫輸出 `prepared.jsonl`。文字、original_labels、speaker_id、來源資訊、發話邊界與順序原樣保留。欄位定義見[共用序列格式](../../sequence-format.md#preparedjsonl)。

## 正式標註

目前採用 `annotation_runs/fine-2026-11-19-final/` 的完整結果，共 248 批，每批最多 50 段對話。標註模型為 `gpt-6-sol`、推理設定 `medium`，實際分類、原則與提示以 run 內快照為準。

正式 `annotations.jsonl` 以 `--llm-only` 整合，全部 `labels` 與候選 `llm_labels` 一致，不混入來源標籤。`original_labels` 僅保留供回查，`verified` 維持 `false`。69 則 `unknown` 原樣保留。執行方式與欄位契約見[標註與整合流程](../../annotation/README.md)及[序列格式](../../sequence-format.md)。

[label_mapping.json](label_mapping.json) 提供來源標籤對應；目前純 LLM 整合不使用此檔。

## 標註審閱與保存

本次標註審閱已結案，採用 E。研究依據、實驗證據與可沿用的經驗分別由下列文件負責，不另建結案報告。

| 文件 | 保留內容 |
|---|---|
| [跨資料集審閱參考](../../annotation/README.md#跨資料集的審閱參考) | 比較與抽查方法、新來源可注意的情境。 |
| [分類設計與研究查核](../../../taxonomy/taxonomy-fine-discussion.md) | 研究原意、合併取捨及現行定義的依據。 |
| [E 定稿與全量比較](annotation_runs/fine-2026-11-19-final/comparison.md) | 全量驗收、數量與比例、前 50 批五輪比較、結案判斷及證據索引。 |
| [C 完整案例與討論](annotation_runs/fine-2026-11-19-2/review-discussion.md#review-conclusions) | 完整對話、各輪標籤與理由、人工判斷、使用者決定及有效複核更正。 |
| [D 定義試驗](annotation_runs/fine-2026-11-19-3/comparison.md#逐例討論)／[E 獨立複核](annotation_runs/fine-2026-11-19-final/gemini-review.md#codex-c001) | 程度措辭造成的縮限案例，以及 Gemini 意見與 Codex 查核更正。 |

### Run 保存評估

2026-11-20 盤點如下。大小是文件整理前的檔案內容總量，壓縮值由完整 run 的 gzip 串流估算，單位 MiB。本次只評估，尚未封存或刪除。

| 代號／run | 用途 | 已完成批次 | 原始／壓縮約量 | 建議 |
|---|---|---:|---:|---|
| A：[fine-2026-11-14](annotation_runs/fine-2026-11-14/run.json) | 舊版全量基準 | 248 | 89.3／20.6 | 保留。日後很少比較時可完整封存。 |
| B：[fine-2026-11-19-1](annotation_runs/fine-2026-11-19-1/run.json) | 更新分類、仍傳入判讀界線 | 50 | 52.9／10.8 | 可封存，保留快照與比較證據。 |
| C：[fine-2026-11-19-2](annotation_runs/fine-2026-11-19-2/run.json) | 核心定義與規則，不傳入界線 | 50 | 53.3／10.4 | 可封存批次資料，完整案例庫維持可讀。 |
| D：[fine-2026-11-19-3](annotation_runs/fine-2026-11-19-3/run.json) | curiosity「較強的」及 gratitude／confidence 定義試驗 | 50 | 48.7／9.5 | 可封存，保留逐例討論。 |
| E：[fine-2026-11-19-final](annotation_runs/fine-2026-11-19-final/run.json) | curiosity「增進理解」，目前採用版本 | 248 | 86.7／19.5 | 完整保留，作正式標註來源與後續比較基準。 |

五輪合計約 331 MiB，沒有急迫的空間壓力。B／C／D 合計約 154.9 MiB，完整壓縮約 30.7 MiB，可減少約 124 MiB；若另外保留未壓縮報告與快照供閱讀，實際節省略少。這三輪皆預建 248 批，第 51–248 批尚未執行的 input／prompt 約占 95.9 MiB。

**建議保留 A、E，將 B／C／D 列為可封存，不直接刪除。** 中間輪仍是五輪比較與案例的來源。日後封存時，報告、比較 JSON、run 設定及分類／規則快照留在原處供閱讀，批次資料完整壓縮保存；查核原始候選時還原到原路徑。確認封存內容、雜湊與試解壓通過後，再移除已封存的批次目錄。不要零碎刪除 `events.jsonl` 或 `response.json`，既有結果驗證仍會讀取它們。

`annotation_runs/` 整個目錄受 Git 忽略，包含這些報告，Git 提交不會保存它們。備份範圍沿用[資料保存規範](../../README.md#保存原則)。

## 資料驗收

下載包的預期雜湊見 [source.json](source.json)。原始三個切分共 13,118 段對話；來源 readme 的 11,318 為不一致記載，以實際檔案為準。

| 原始切分 | 輸入對話 | 保留對話 | 移除重複 |
| --- | ---: | ---: | ---: |
| test | 1,000 | 996 | 4 |
| validation | 1,000 | 991 | 9 |
| train | 11,118 | 10,385 | 733 |
| 合計 | 13,118 | 12,372 | 746 |

整理後共 97,564 則發言。prepared 與 extracted 的原文、說話者、ID、切分及順序一致；正式標註與 prepared 逐筆對齊。ID 與完整對話均唯一，標籤合法且符合互斥規則。去重後筆數不同於原始資料集，後續評估使用整理後的切分。

來源轉換測試：

```bash
uv run python -m unittest data.sources.dailydialog.test_structure
```

訓練與評估入口見[長文本任務](../../../tasks/long_text/README.md)。
