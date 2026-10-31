# DailyDialog

英文日常對話來源，資料介紹見[原始論文](https://aclanthology.org/I17-1099/)，適配性與使用限制見[來源總表](../../text-source-acquisition-plan.md)。

## 取得方式

使用 [diixo/daily-dialogs-dataset](https://github.com/diixo/daily-dialogs-dataset) 的第三方 GitHub 鏡像，下載網址固定到 Git commit。版本與預期 SHA-256 以 [source.json](source.json) 為準，校驗碼依據 [Hugging Face datasets 2.0.0 的原始下載紀錄](https://github.com/huggingface/datasets/blob/2.0.0/datasets/daily_dialog/dataset_infos.json)。

在專案根目錄執行下載與驗證，再解開外層及三個切分壓縮檔：

```bash
uv run python -m data.common.download dailydialog
uv run python -m zipfile -e data/sources/dailydialog/raw/ijcnlp_dailydialog.zip data/sources/dailydialog/raw
uv run python -m zipfile -e data/sources/dailydialog/raw/ijcnlp_dailydialog/train.zip data/sources/dailydialog/raw/ijcnlp_dailydialog
uv run python -m zipfile -e data/sources/dailydialog/raw/ijcnlp_dailydialog/validation.zip data/sources/dailydialog/raw/ijcnlp_dailydialog
uv run python -m zipfile -e data/sources/dailydialog/raw/ijcnlp_dailydialog/test.zip data/sources/dailydialog/raw/ijcnlp_dailydialog
```

## 原始檔案

`raw/ijcnlp_dailydialog.zip` 保留下載的壓縮包，其餘內容解開至 `raw/ijcnlp_dailydialog/`：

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

## 取得驗收

2026-10-30 下載的 ZIP 為 4,475,921 bytes，SHA-256 與歷史下載紀錄一致。外層與三個內層 ZIP 均通過完整性檢查，解壓檔逐位元組比對一致。

| 切分       | 對話檔行數 | 情緒檔行數 | 對話行為檔行數 |
| ---------- | ---------- | ---------- | -------------- |
| train      | 11,118     | 11,118     | 11,118         |
| validation | 1,000      | 1,000      | 1,000          |
| test       | 1,000      | 1,000      | 1,000          |

全量的文字、情緒、對話行為與主題檔各有 13,118 行。下載來源的 `readme.txt` 將對話總數寫為 11,318，與實際檔案不符，盤點以實際行數為準。上述檢查只確認取得完整性與檔案行數，逐段發話與標籤數量的對齊留待資料整理時驗收。

目前只保存原始壓縮包與解壓內容，未清洗，也未產生 prepared 或專案標註。後續依[共用流程](../../README.md#處理流程)確認清洗與 ID 規則，再按[序列格式](../../sequence-format.md)整理。
