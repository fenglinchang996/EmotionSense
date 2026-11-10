# 訓練分類對應

本文件說明 fine 標註如何轉為訓練輸出。標籤的定義與判讀界線見[Fine 分類定義](taxonomy-fine.md)。分類對應改變輸出粒度，不改寫原始標註。

## 分類對應

目前以 `go-compact` 為主要訓練方案，保留 `go` 與 `basic` 供不同輸出粒度使用。

| 方案 | 輸出類數（含 neutral） | 用途與主要差異 |
| --- | ---: | --- |
| [go](mapping-fine-to-go-v1.json) | 28 | 採用 GoEmotions 的輸出類別與順序，同名 fine 標籤直接對應，其餘不納入輸出。 |
| [go-compact](mapping-fine-to-go-compact-v1.json) | 24 | 在 go 基礎上，合併 annoyance→anger、excitement→joy、grief→sadness、nervousness→fear。 |
| [basic](mapping-fine-to-basic-v1.json) | 7 | 保留六種情緒與 neutral，來源群組沿用 go-compact，其餘不納入輸出。不依 fine 的 core 欄位選類別。 |

完整來源對應、輸出順序與 `unmapped_sources` 以各 JSON 為準。檔案依 `mapping-{source_version}-to-{target_version}-{mapping_version}.json` 命名，檔內記錄相同三個欄位。

研究與取捨理由見討論紀錄的[研究參考](taxonomy-fine-discussion.md#訓練分類對應的研究參考)與[滿意感的處理](taxonomy-fine-discussion.md#go系列與-basic-的滿意感處理)。

## 資料排除規則

短文本含有任一 `unmapped_sources` 標籤時，整筆資料在套用該對應的訓練、驗證與測試中排除，不轉成全零 target 或其他標籤。

長文本與對話則逐 unit 移除 `unmapped_sources` 標籤，再對應剩餘標籤。沒有剩餘標籤的 unit 不參與 loss 與評估，文字仍保留作為上下文。全零 target 僅作為無答案的占位值，不視為所有類別皆為負例。原始標註、合併檔及固定切分檔保留完整紀錄與 fine 標籤。

## 輸出解讀

- 合併類別表示來源標籤的聯集，不表示來源概念同義。即使輸出名稱與 fine ID 相同，也應依完整來源群組解讀。例如 go-compact／basic 的 fear 包含緊張與焦慮，joy 包含興奮與熱情高昂。
- 來源原標籤先由各來源匯入程式對應為 fine，訓練時再套用本文件的方案。對應後仍保留多標籤，不強制取單一類別。
- go 的中文名稱沿用專案譯名。GoEmotions 的 neutral 用於無法確定文本表達任何列出情緒的情況；本專案 fine 另將資訊不足列為 unknown，兩者不直接互換。
