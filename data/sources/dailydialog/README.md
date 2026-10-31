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

目前僅處理分隔與發話前後空白，尚未去重，也未產生 prepared 或專案標註。後續 extract／prepare 的清洗與篩選規則依[共用流程](../../README.md#處理流程)討論確認，再按[序列格式](../../sequence-format.md)輸出。
