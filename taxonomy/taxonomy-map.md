# 訓練分類對應

本文件說明訓練階段如何將 `fine` 標註轉換為模型輸出。這個步驟只調整輸出粒度，不會改動原始標註；各標籤定義見[Fine 分類定義](taxonomy-fine.md)。

## 分類對應

目前主要採用 `go-compact`，另保留 `basic` 供需要精簡類別數量的情境使用。

| 方案 | 輸出類數（含 neutral） | 說明 |
| --- | ---: | --- |
| [go-compact](mapping-fine-to-go-compact-v2.json) | 27 | 保留 `fine` 中對應 GoEmotions 的 26 類與 `neutral`，其餘略過。 |
| [basic](mapping-fine-to-basic-v1.json) | 7 | 保留 Ekman 六種基本情緒（不含 `contempt`）與 `neutral`，將 `annoyance` 併入 `anger`、`excitement` 併入 `joy`、`nervousness` 併入 `fear`，其餘略過。 |

各方案的完整對應表、輸出順序與略過清單（`unmapped_sources`）以 JSON 檔為準。檔案統一命名為 `mapping-{source_version}-to-{target_version}-{mapping_version}.json`，檔內亦記錄這三個版本欄位。

## 未對應標籤

列在 `unmapped_sources` 中的 `fine` 標籤會直接排除在該方案輸出之外，不會轉成 `neutral` 或其他替代類別。訓練與評估階段對這類樣本的處理方式，見[短文本任務](../tasks/short_text/README.md#資料流)與[長文本任務](../tasks/long_text/README.md#模型與評估)。

## 輸出解讀

- 合併後的類別代表所屬 `fine` 標籤的聯集，閱讀輸出時要看它實際涵蓋的來源。例如 `basic` 的 `fear` 包含緊張與焦慮，`joy` 也涵蓋興奮與熱情高昂。
- 使用外部資料集的原始標籤時，會先在整合階段轉成 `fine`，訓練時再套用這裡的方案；轉換後仍維持多標籤格式。
- GoEmotions 原本會將「無法判斷」也歸入 `neutral`，而本專案另以 `unknown` 區分資訊不足的情況，解讀 `neutral` 時與原資料集略有差異。
