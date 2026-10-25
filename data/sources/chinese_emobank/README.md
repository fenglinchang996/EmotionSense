# Chinese EmoBank

本專案使用 [NYCU-NLP/Chinese-EmoBank](https://github.com/NYCU-NLP/Chinese-EmoBank) 的固定版本；原始網址與各檔 SHA-256 記在 [source.json](source.json)。`raw/` 保留取得時的檔案內容。

| 原始目錄   | 內容                                 | 本階段用途                       |
| ---------- | ------------------------------------ | -------------------------------- |
| `CVAW_SD/` | 單詞的正負向與喚醒度                 | 詞彙輔助資料，不作短文本情緒真值 |
| `CVAP_SD/` | 短語的正負向與喚醒度                 | 短語輔助資料，不作短文本情緒真值 |
| `CVAS_SD/` | 來源標為單句的文本及其正負向、喚醒度 | 以原資料列為單位標註             |
| `CVAT_SD/` | 多句文本及其正負向、喚醒度           | 以原資料列為單位標註             |

每組有五個編號檔及一個 `all` 檔；兩者內容有重複，不直接串接。匯入時須按 `No.` 核對，尤其 `CVAT` 的兩種版本並不完全相同。這些編號檔沒有標示為訓練／驗證／測試切分。

短文本標註的 `source.dataset` 使用 `chinese_emobank`。`source.record_id` 只作回查：CVAS 用 `CVAS-0001` 起編，數字是 `CVAS_all.csv` 的資料列順序（不含標題列）；CVAT 用 `CVAT-0000` 起編，數字直接取原始 `No.`，補零至四位。CVAP 是短語集，不屬這次的短文本標註。

## 原始檔核對

2026-10-23 核對：`CVAW_all_SD.csv` 有 5,512 列；`CVAP_all_SD.csv` 有 2,250 列；`CVAS_all.csv` 有 2,583 列。來源論文／README 分別報告 5,512、2,998、2,582 筆，因此使用前應以固定版本的實際檔案為準並記錄差異。

`CVAT_all_SD.csv` 雖以 `.csv` 命名，實際以 Tab 分欄。它有 2,971 個資料實體行，其中 40 行不是完整的七欄記錄：ID 2778 附近有拼接與斷裂，另有 ID 2931–2968 的 38 行重複且缺欄。單純以其他編碼或替代字元讀取，無法補回缺失的資料列。

五個 `CVAT_1_SD.csv` 至 `CVAT_5_SD.csv` 共有 2,954 筆完整記錄；`all` 檔有 2,931 筆完整、可解碼的記錄。兩邊共同的 2,916 個 ID 中，2,915 筆內容完全一致；只有 ID 2065 的 `Arousal_SD` 不同：`all` 檔為 2.062，編號檔為 1.199。另外，15 個 ID 只在 `all` 檔有完整記錄，38 個 ID（2778–2815）只能從編號檔取得完整記錄。因此 `all` 檔不是五個編號檔的完整集合。六檔按 `No.` 對照後可找齊 0–2968 共 2,969 個 ID；ID 2065 尚無依據決定採用哪個值，正式使用時應標記或排除。

CVAS 可見短片段和缺少標點的文本；第一階段對 CVAS、CVAT 都以原始資料列為標註單位，不依[參考長度](../../text-collection-scope.md)拆分或排除。無法判斷情緒的案例另行記錄。

## 本專案短文本初步標註

執行 `python3 -m data.sources.chinese_emobank.prepare`，可由原始檔重建 `prepared/short-text.jsonl`，只包含原文與來源 ID。其欄位見[短文本格式](../../short-text-annotation-format.md)。

2026-10-23 依[分類 v1](../../../taxonomy/taxonomy-v1.jsonl)與[通用標註原則](../../../docs/target-definition.md)重新標註 CVAS 2,583 筆、CVAT 2,969 筆原文，結果在[目前標註檔](annotations/short-text.jsonl)。由 Codex 逐筆判讀原文；每筆仍以來源資料列為單位。CVAT 使用完整可解碼的 `all` 記錄，缺漏 ID 由五個編號檔補齊。標註時沒有把來源的正負向、喚醒度或類別當成情緒答案。

目前標註全部維持 `verified: false`，尚待人類逐筆檢核。`evidence` 是 AI 提供的選標依據，不能視為已驗證理由；標註檔不能直接當作測試真值。這次直接標註未留存確切模型、reasoning 設定或固定指引版本，因此 `labeler` 的對應欄位為 `null`，不作事後推測。
