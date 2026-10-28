# Chinese EmoBank

本專案使用 [NYCU-NLP/Chinese-EmoBank](https://github.com/NYCU-NLP/Chinese-EmoBank) 的固定版本；原始網址與各檔 SHA-256 記在 [source.json](source.json)。`raw/` 保留取得時的檔案內容。

| 原始目錄   | 內容                                 | 用途                             |
| ---------- | ------------------------------------ | -------------------------------- |
| `CVAW_SD/` | 單詞的正負向與喚醒度                 | 詞彙輔助資料，不作短文本語料     |
| `CVAP_SD/` | 短語的正負向與喚醒度                 | 短語輔助資料，不作短文本語料     |
| `CVAS_SD/` | 來源標為單句的文本及其正負向、喚醒度 | 以原資料列為單位清洗與提取       |
| `CVAT_SD/` | 多句文本及其正負向、喚醒度           | 以原資料列為單位清洗與提取       |

每組有五個編號檔及一個 `all` 檔；兩者內容有重複，不直接串接。匯入時須按 `No.` 核對，尤其 `CVAT` 的兩種版本並不完全相同。這些編號檔沒有標示為訓練／驗證／測試切分。

短文本準備的 `source.dataset` 使用 `chinese_emobank`。`source.record_id` 只作回查：CVAS 用 `CVAS-0001` 起編，數字是 `CVAS_all.csv` 的資料列順序（不含標題列）；CVAT 用 `CVAT-0000` 起編，數字直接取原始 `No.`，補零至四位。CVAP 是短語集，不屬短文本準備。

## 原始檔核對

2026-10-23 核對：`CVAW_all_SD.csv` 有 5,512 列；`CVAP_all_SD.csv` 有 2,250 列；`CVAS_all.csv` 有 2,583 列。來源論文／README 分別報告 5,512、2,998、2,582 筆，因此使用前應以固定版本的實際檔案為準並記錄差異。

`CVAT_all_SD.csv` 雖以 `.csv` 命名，實際以 Tab 分欄。它有 2,971 個資料實體行，其中 40 行不是完整的七欄記錄：ID 2778 附近有拼接與斷裂，另有 ID 2931–2968 的 38 行重複且缺欄。單純以其他編碼或替代字元讀取，無法補回缺失的資料列。

五個 `CVAT_1_SD.csv` 至 `CVAT_5_SD.csv` 共有 2,954 筆完整記錄；`all` 檔有 2,931 筆完整、可解碼的記錄。兩邊共同的 2,916 個 ID 中，2,915 筆內容完全一致；只有 ID 2065 的 `Arousal_SD` 不同：`all` 檔為 2.062，編號檔為 1.199。另外，15 個 ID 只在 `all` 檔有完整記錄，38 個 ID（2778–2815）只能從編號檔取得完整記錄。因此 `all` 檔不是五個編號檔的完整集合。六檔按 `No.` 對照後可找齊 0–2968 共 2,969 個 ID；ID 2065 尚無依據決定採用哪個值，正式使用時應標記或排除。

CVAS 可見短片段和缺少標點的文本；對 CVAS、CVAT 都以原始資料列為單位提取，不依[參考長度](../../text-collection-scope.md)拆分或排除。

## 本專案短文本準備

在專案根目錄依序執行：

```bash
uv run python -m data.sources.chinese_emobank.extract
uv run python -m data.sources.chinese_emobank.classify_scope --model gemma4:31b:cloud
uv run python -m data.sources.chinese_emobank.prepare
```

`extract.py` 從 raw 產生 `candidates/short-text.jsonl`，保留原文、穩定 Id、原始單位與 CVAT `Category`。CVAT 使用完整可解碼的 `all` 記錄，缺漏 Id 由五個編號檔補齊。`classify_scope.py` 只讀 candidates，將每筆的完整輸入、分類結果、提示詞版本與模型名稱依 Id 寫入 `scope-decisions/short-text.jsonl`。已保存且輸入相同的 Id 不重判；文字或來源線索變動會停止並要求檢查。此決策檔包含原文，受 Git 忽略，跨環境重跑前須備份。`prepare.py` 合併並驗證兩份檔案，不呼叫模型。`prepared/short-text.jsonl` 含原文、來源與 `scope`（CVAS 2,583 筆、CVAT 2,969 筆，共 5,552 筆）。

分類依據是[收集範圍](../../text-collection-scope.md)與 [`classify_scope.py`](classify_scope.py) 的 v2 提示詞。CVAS 原始資料列稱為句子，但仍需判斷是否為未完片段。CVAT 的 `Category` 只提供來源線索，不直接決定每筆的 F／G／T。兩組資料都不因缺乏原篇資訊就推定為摘錄。當模型同時給 F01、F09 時，程式移除沒有來源依據的 F09，並將 F 軸的 `classified_by` 記為 `rule`。單獨標 F09 的片段不受這條規則影響。其餘 F 邊界與 G／T 交由使用者確認的 Ollama `gemma4:31b:cloud` 判斷，原文會送至 Ollama 雲端。無足夠依據的軸保留空陣列及 `null`，不強行填碼。分類程式分批限制輸入長度、驗證回覆並統計各軸結果。原始正負向與喚醒度分數不直接映射為情緒標籤。
