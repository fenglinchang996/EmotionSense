---
name: short-text-labeling
description: Plan, label, or review prepared short-text records using the project taxonomy and annotation format. Decide the labeler with the user; direct LLM annotation and Ollama are options.
---

# 短文本情緒標註

交付來源 `short_text/annotations.jsonl` 的正式決策。資料格式依[短文本資料格式](../../../data/short-text-format.md)，欄位與保存操作依 [data/README.md](../../../data/README.md)。

## 執行步驟

1. **讀取判讀依據**：讀取本次分類的 JSONL 定義、對應判讀文件與來源 README。預設使用 [taxonomy-fine.jsonl](../../../taxonomy/taxonomy-fine.jsonl) 及 [Fine 標註原則](../../../taxonomy/taxonomy-fine.md#標註原則)，不要憑記憶推定標籤界線。
2. **確認標註設定**：與使用者決定資料集、範圍、分類版本、由誰標註及執行方式、輸出位置。LLM 的 `labeler.model` 與 `labeler.reasoning` 必須有實際設定依據，不猜測或硬編碼。沿用本次對話已確認的設定，僅詢問缺少的資訊。
3. **先選取再標註**：依[待標註清單操作](../../../data/README.md#待標註清單)產生清單並取本批文字。標註者工作脈絡只保留本批原文與分類依據，不附來源標籤、生成種子或舊答案；人工覆核則讀取待確認的答案及其依據。
4. **逐批保存與驗收**：依[批次保存操作](../../../data/README.md#批次保存與唯讀驗收)保存正式決策並驗收，再接續下一批。一般選取與強制重跑的批次管理不同，依共用操作執行，不自行改寫正式歷史。
5. **回報交付結果**：說明已處理範圍、保存與驗收結果、剩餘筆數。單筆語境不足依分類定義處理；若遇到影響整批的共同規則疑義，先提出具體例子討論。
