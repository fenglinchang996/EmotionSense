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
  "record_id": "train-000022",
  "units": [
    {
      "text": "How do you like the pizza here ?",
      "emotion": "happiness",
      "act": "question"
    },
    {
      "text": "Perfect . It really hits the spot .",
      "emotion": "happiness",
      "act": "inform"
    }
  ]
}
```

- `record_id` 使用原始切分名稱與從 1 起算、補六位的原始行號。保留 `validation` 名稱，紀錄不重新編號。
- `units` 按 `__eou__` 分隔並保持原順序，移除最後分隔符後的空白尾項，再以 `str.strip()` 移除每個發話的前後空白。內部空白、標點、拼字與大小寫全部保留。
- emotion 與 act 依原始代碼一對一轉為來源英文名稱，對照定義集中在程式的 `EMOTIONS`、`ACTS`。這不是 fine 映射，`no emotion` 與 `happiness` 不改名為 `neutral` 或 `joy`。
- 不放 topic、split 或推測的說話者欄位。切分由檔名識別，record ID 也保留切分前綴。
- 不篩選或去重。相同對話出現在不同位置、切分，或有不同原標籤時，各自保留。

程式先驗證三個切分，再寫入結果。檔案缺漏、空檔、行數或逐發話標籤數量不一致、空白發話、結尾分隔符異常、未知標籤代碼都會報錯，不截斷或自動修復。通過後逐檔原子替換；內容相同時不重寫。structured 可由 raw 重建，不手動維護。

## long_text 擷取

在專案根目錄執行：

```bash
uv run python -m data.sources.dailydialog.long_text.extract
```

[`long_text/extract.py`](long_text/extract.py) 依 `test → validation → train` 讀取 structured，每份檔案按原始行序處理，合併輸出 `long_text/candidates.jsonl`。

- 去重鍵是所有 `unit.text` 按順序組成的 tuple。只有發話數量、邊界、順序與文字全部相同，才視為重複。
- 第一次遇到的對話保留，後續重複的跳過。同切分自然保留原始行號最小者。
- 保留該筆的 ID 與完整 emotion／act，即使其他副本標籤不同也不改寫、不合併、不清空。
- 不以單一發話去重，不再清洗文字，不依長度或情緒篩選。structured 保留所有副本供回查。

candidates 每行一段完整對話，欄位如下：

| 欄位 | 內容 |
| --- | --- |
| `source` | `dataset` 固定為 `dailydialog`，`record_id` 沿用保留紀錄的 ID。 |
| `kind` | 固定為 `dialogue`。 |
| `source_split` | 保留來源切分歸屬，`validation` 依共用序列格式寫為 `dev`；ID 仍保留 `validation-` 前綴。 |
| `units` | 保留原順序與每個發話的 `text`、`emotion`、`act`，另加 `speaker_id: null`。不推測說話者。 |

後續 prepared／annotations 的欄位及原標籤使用邊界見[共用序列格式](../../sequence-format.md)。

程式在終端輸出各切分的輸入、保留、移除筆數，以及重複組數、emotion 衝突組數、act 衝突組數。一組指相同完整對話的所有副本；只要組內任一副本的某個發話標籤不同，對應欄位就計為一組衝突。同一組可以同時有兩種衝突，統計不影響去重結果，不另存報表檔。

structured 必須符合來源格式與原始行號，缺檔、空檔、無效欄位、文字前後仍有空白或未知標籤均報錯。全部讀取成功後才原子替換 candidates，內容相同時不重寫。

## long_text 準備

完成 extract 後，在專案根目錄執行：

```bash
uv run python -m data.sources.dailydialog.prepare --task long_text
```

來源入口只負責轉交 [`long_text/prepare.py`](long_text/prepare.py)，也可直接執行 `uv run python -m data.sources.dailydialog.long_text.prepare`。

prepare 讀取既有 `long_text/candidates.jsonl`，移除每個 unit 的 emotion／act 後輸出 `long_text/prepared.jsonl`。其餘欄位、文字、發話邊界與順序原樣保留，不新增清洗、篩選或去重。原標籤仍留在 candidates／structured，正式輸出欄位依[共用序列格式](../../sequence-format.md#preparedjsonl)。

輸入驗收包含：

- JSON 結構、必要欄位與型別正確，對話及發話文字非空，文字前後無空白。
- dataset 為 `dailydialog`、kind 為 `dialogue`、speaker_id 為 `null`，emotion／act 為合法來源名稱。
- record_id 符合原始切分名稱與六位正行號，與 source_split 對應。允許去重留下的缺號。
- ID 與完整對話均唯一，重複時報錯，不再次去重。

candidates 缺檔時提示先執行 extract，不自動重跑上游。全部驗收成功後才原子替換 prepared，內容相同時不重寫。終端回報輸出對話數、發話數與各切分筆數，不寫死資料總量，也不產生 annotations。

## long_text 原標籤匯入與整合

完成 prepared 後執行：

```bash
uv run python -m data.sources.dailydialog.long_text.import_annotations
uv run python -m data.long_text.integrate_annotations dailydialog \
  --taxonomy-version fine \
  --labeler '{"kind":"human","model":null,"reasoning":null}'
```

[`long_text/import_annotations.py`](long_text/import_annotations.py) 以 prepared 為範圍，依 record_id 查找 candidates，核對完整文字、發話邊界、順序、speaker_id、kind 與切分。缺少對應來源或內容不符時報錯，不重跑上游。

來源 emotion 依程式的 `LABEL_MAP` 轉為 fine：`happiness → joy`、`no emotion → neutral`，其餘五類同名對應。這是來源標籤的初始匯入答案，尤其 neutral 採近似對應，尚未依 fine 逐筆覆核。act 不匯入，原始標籤仍留在 candidates／structured。

每次匯入新增一份 `long_text/annotations_candidate/<時間>-original.jsonl`。每筆保存完整快照及全部 units 的決策，taxonomy_version 為 fine，record 層級的 labeler 為 human、model／reasoning 為 null，verified 為 false。沒有來源 evidence 就省略，不補造理由。欄位與快照規則見[序列格式](../../sequence-format.md)。

匯入會查找所有既有候選批次。相同完整快照、分類、標註者與來源決策已存在時，不新增批次、不刷新時間，避免重跑匯入覆蓋後續修訂。來源答案變動時新增完整 record，既有批次保留。

共用 [`integrate_annotations.py`](../../long_text/integrate_annotations.py) 依指定分類與標註者整合成 `long_text/annotations.jsonl`。任一 prepared record 缺少相符的完整候選就報錯。全部通過才替換輸出，內容相同時不重寫。訓練七類輸出使用[泛用 basic 映射](../../../taxonomy/taxonomy-map.md#訓練映射)。

## 資料驗收

2026-10-30 下載的 ZIP 為 4,475,921 bytes，SHA-256 與歷史下載紀錄一致。外層與三個內層 ZIP 均通過完整性檢查，解壓檔逐位元組比對一致。

2026-10-31 完成 structured 整合與全量比對：

| 切分 | 對話檔行數 | 情緒檔行數 | 對話行為檔行數 | structured 紀錄數 | 發話數 |
| --- | ---: | ---: | ---: | ---: | ---: |
| train | 11,118 | 11,118 | 11,118 | 11,118 | 87,170 |
| validation | 1,000 | 1,000 | 1,000 | 1,000 | 8,069 |
| test | 1,000 | 1,000 | 1,000 | 1,000 | 7,740 |

每筆 ID 唯一，所有發話文字與原分隔結果移除前後空白後完全一致，英文標籤反向對照代碼後與原檔逐項一致。重跑後三份輸出的位元組與修改時間不變，raw 檔案與壓縮包內容仍一致。原始重複紀錄與標籤歧異原樣保留。

全量的文字、情緒、對話行為與主題檔各有 13,118 行。下載來源的 `readme.txt` 將對話總數寫為 11,318，與實際檔案不符，盤點以實際行數為準。

轉換與異常輸入測試：

```bash
uv run python -m unittest data.sources.dailydialog.test_structure
```

2026-10-31 完成 long_text candidates 擷取與全量比對：

| 原始切分 | 輸入對話 | 保留對話 | 移除重複 |
| --- | ---: | ---: | ---: |
| test | 1,000 | 996 | 4 |
| validation | 1,000 | 991 | 9 |
| train | 11,118 | 10,389 | 729 |
| 合計 | 13,118 | 12,376 | 742 |

candidates 共 97,651 個發話。重複對話共 687 組，其中 emotion 衝突 346 組、act 衝突 293 組。去重後的切分筆數已不同於原始版本，後續評估需標明使用整理後的資料。

獨立按完整對話分組、依切分優先序與原始行號選取，再逐筆比對 candidates 的文字、標籤、ID、切分與輸出順序，全部一致。ID 與完整對話均唯一，重跑位元組與修改時間不變，raw／structured 未變動。

去重、上下文與發話邊界保留、原標籤優先序、衝突組數與異常輸入測試：

```bash
uv run python -m unittest data.sources.dailydialog.long_text.test_extract
```

2026-11-01 完成 prepared 轉換與全量比對。對話數、發話數與切分筆數均與上述 candidates 驗收結果一致。逐筆確認僅移除 emotion／act，文字、speaker_id、ID、切分與所有順序均未變動，輸出符合序列欄位規範。

來源入口與直接執行結果一致，重跑位元組與修改時間不變，raw／structured／candidates 未變動。轉換與異常輸入保護測試：

```bash
uv run python -m unittest data.sources.dailydialog.long_text.test_prepare
```

2026-11-02 完成 fine 候選批次與 annotations 整合。結果覆蓋上述 prepared 全部對話與發話，完整快照與逐 unit 標籤皆對齊。labeler／verified 均在 record 層級，保留來源人工標註及原保存時間，verified=false。來源標籤數量如下：

| 匯入標籤 | 發話數 |
| --- | ---: |
| neutral | 81,328 |
| anger | 922 |
| disgust | 313 |
| fear | 153 |
| joy | 12,169 |
| sadness | 1,067 |
| surprise | 1,699 |

重匯入不新增批次，重整合的 annotations 位元組與修改時間不變。raw／structured／candidates／prepared 的 SHA-256 均與調整前一致。

完整候選、原標籤對照、labeler／taxonomy 篩選、evidence 保留、A → B → A、時間衝突與重跑測試：

```bash
uv run python -m unittest data.sources.dailydialog.long_text.test_import_annotations
```
