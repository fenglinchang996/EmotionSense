---
name: short-text-labeling
description: Plan, label, or review prepared short-text records using the project taxonomy and annotation format. Decide the labeler with the user; direct LLM annotation and Ollama are options.
---

# 短文本情緒標註

本技能用於對 `data/sources/<dataset>/short_text/prepared.jsonl` 進行短文本情緒標註或複核。

## 執行流程

1. **讀取基準檔案**：直接讀取分類定義（預設為 [`taxonomy/taxonomy-fine.jsonl`](../../../taxonomy/taxonomy-fine.jsonl)）與[資料目錄的短文本標註規範](../../../data/README.md#短文本情緒標註決策)。
2. **確認任務範圍**：開始寫入前，與使用者共同決定：
   - 由誰標註及如何執行：與使用者確認人工或 LLM 及執行方式
   - 目標資料集與筆數範圍（例如全部或指定區間）
   - 使用的 `taxonomy_version`（預設為 `fine`）
   - 若由 LLM 標註，確認 `labeler.model`（實際模型名稱）與 `labeler.reasoning`（思考強度或設定）；LLM 自身未必能得知外部設定，禁止自行猜測或硬編碼。人工標註時兩欄皆為 `null`
   - 輸出檔案路徑（預設為 `data/sources/<dataset>/short_text/annotations.jsonl`，不覆蓋已人工確認 `verified: true` 的紀錄）
3. **呼叫模型前選取**：依[共用待標註清單工具](../../../data/README.md#待標註清單)，以已確認的 taxonomy version、model 與 reasoning 產生工作清單，再取本批文字。共用工具會依原文群組與最新決策跳過相同 labeler 及已人工確認的紀錄。更換提示詞或規則而需重跑相同 labeler 時，明確使用 `--force`。其他 taxonomy version 必須在選取時就以 `--taxonomy` 指定分類檔，保存時沿用同一設定。
4. **保存與驗證**：標註者只讀本批原文，依[共用決策保存規範](../../../data/README.md#批次保存與唯讀驗收)匯入。重標使用 `--revise` 並明確提供 `--change-reason`；人工確認使用 `--confirm --change-reason`，保留原 labeler。所有批次使用正式格式，官方人工標籤也須經本專案標準覆核才算 verified。時間由保存工具產生，不自行填寫或改寫正式歷史。執行 `uv run python -m data.common.annotation_inspect <dataset>` 驗收目前 fine 訓練契約，一般流程再以本次相同參數重建清單；`--force` 改依共用文件固定本次批次，逐批執行一次。其他 taxonomy version 在保存時提供對應分類檔驗證。若只標註部分紀錄，告知使用者範圍與筆數。

## 判讀規則

- **確認表達者**：只標註當前說話者或敘述者在文字中表達的感受與輔助線索。被描述人物的感受、讀者的感受、事件本身好壞或來源原有標籤，都不直接當成說話者的情緒。引述與對白須先釐清表達者。
- **依原文線索選標，不自動補選廣義標籤**：每筆原文以整筆為單位判斷，不拆句，也不補造背景或動機。可複選多個有獨立線索支持的標籤；但選了具體細類（如 `amusement`、`excitement`、`romance`）時，除非另有獨立線索，否則不自動連帶補選同家族較寬的標籤（如 `joy`、`love`）。
- **排除純形式與客服套語**：無情緒線索的公文或客套結尾（如「感謝您的來信」、「期待您的再次光臨」、「很遺憾通知您」）不自動選 `gratitude`、`hope` 或 `regret`；對他人的幫助、分享或善意表達謝意則可選 `gratitude`。
- **中文常見複合感受拆解**：
  - **期待**：表達期盼、渴望或雀躍時，依線索選 `hope`、`desire` 或 `excitement`；偏擔憂則選 `anxiety`。
  - **無奈**：覺得無力改變處境選 `helplessness`；若帶難過、期待落空或不耐，可並列 `sadness`、`disappointment` 或 `annoyance`。
  - **委屈**：因受不公對待或誤解而難過，選 `sadness`，並視語境並列 `anger`、`annoyance` 或 `helplessness`。
  - **心疼、不捨**：對他人受苦或離別的體恤與牽掛，選 `compassion`、`caring` 或 `love`，同時難過可並列 `sadness`。
  - **心酸、鼻酸**：偏內心悲傷或被觸動選 `sadness`；涉及感激或回想往事可並列 `gratitude` 或 `nostalgia`。
- **區分 `neutral` 與 `unknown`**：
  - `neutral`：資訊足夠，但當前說話者未表達分類中的情緒或輔助線索（如完整的客觀敘述）。
  - `unknown`：文字截斷或關鍵語境缺失（含缺乏前後文而無法判斷是字面情緒或反諷），以致無法判斷。不因句子短就自動選 `unknown`。
  - `neutral` 與 `unknown` 均為 `exclusive: true`，必須單獨使用。
- **提供 `evidence`**：直接指出各個已選標籤對應的原文片段與原因（或判為 `neutral`／`unknown` 的原因），不寫未選標籤的排除過程或背景推測。
