---
name: short-text-labeling
description: Label or review prepared short-text records with a user-confirmed instruction version, taxonomy, and file list. Use for direct Codex annotation or review; not for source extraction or model training.
---

# 短文本情緒標註

本 SKILL.md 在技能啟用時載入；以下確認適用於後續主動讀取的任務檔案。每次開始新的標註或複核任務，先依使用者請求選出資料集、`taxonomy_version`、適用的 `data/annotation-instructions/short-text-codex-vN.md`，以及預計讀取的全部任務檔案。向使用者列出每個檔案的路徑與用途，並確認預計寫入的位置；等待使用者明確確認後，才讀取這些檔案或開始標註。即使版本能從上下文推定，仍須確認。若資料集、版本、檔案或輸出位置不明確，先提出具體選項；不得以沉默當作確認。同一任務分批續作可沿用已確認清單；需要讀取清單外檔案或改用其他版本時，先再次確認。

確認後讀取所選[版本化判讀規則](../../../data/annotation-instructions/)、[短文本格式](../../../data/short-text-annotation-format.md)、對應版本的 taxonomy JSONL，以及 `data/sources/<dataset>/prepared/short-text.jsonl`；其他來源說明或分類文件只有列入已確認清單才讀取。`taxonomy/taxonomy.jsonl` 是工作檔，不得自行視為已定稿版本。若確認後發現檔案不存在、版本互相矛盾或輸入不符格式，先說明差異並請使用者決定，不自行換檔或版本。

依已確認的判讀規則標註，按格式文件輸出。`labeler.instruction_version` 填實際使用的指引檔名（不含副檔名），不得固定填 `short-text-codex-v1`。完成後檢查原文、來源、標籤與筆數；不得覆蓋其他候選檔或人類已確認的標籤。

若判讀規則改變，新增版本檔，不改寫已使用的舊版。
