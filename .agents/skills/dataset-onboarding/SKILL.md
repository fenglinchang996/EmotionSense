---
name: dataset-onboarding
description: Onboard or prepare a dataset for the short-text task through short_text/prepared.jsonl. Use when introducing a new short-text source or adapting an existing one.
---

# 短文本資料引入與準備

交付合規的 `short_text/prepared.jsonl` 與來源操作說明。處理流程與目錄依 [data/README.md](../../../data/README.md)，欄位依[短文本資料格式](../../../data/short-text-format.md)。情緒標註交由 [short-text-labeling](../short-text-labeling/SKILL.md)。

## 執行步驟

1. **讀取來源資料**：查閱[來源總表](../../../data/text-source-acquisition-plan.md)、來源 README、官方說明及可得的論文。評估語言與語域、獨立短文本適配性、原標籤性質及使用限制。
2. **盤點與抽樣**：檢查來源檔案及既有工具。用程式掃描全量筆數、欄位、缺漏與長度分布，只將摘要與少量分層樣本送入工作脈絡，不逐筆閱讀整個資料集。抽樣範圍依[覆蓋統計規範](../../../data/text-collection-scope.md#分類判定與覆蓋統計)。
3. **確認準備方案**：提出適配性結論、清洗與過濾規則、`record_id` 方案及既有切分的處理方式。依專案指引，清洗與 ID 方案須經使用者確認才執行；本次對話已確認的事項直接沿用。
4. **實作與執行**：依來源特性安排取得、解析、提取與準備步驟，輸出 prepared。來源 README 只記本來源的規則、限制與實際指令，通用契約以連結引用。若另做 F／G／T 評估，依[收集範圍規範](../../../data/text-collection-scope.md#分類判定與覆蓋統計)確認判定方式後獨立處理。
5. **檢查與交付**：執行來源準備工具，核對輸入、排除、去重與輸出筆數，檢查輸出符合短文本格式。回報 prepared 路徑、處理摘要與尚未解決的來源問題，再銜接標註流程。
