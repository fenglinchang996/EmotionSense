# 訓練映射

本文件負責將 fine 標註轉換為模型輸出的規則。標籤定義、判讀界線、詞彙取捨及分類版本規則見[Fine 分類定義](taxonomy-fine.md)。映射改變訓練輸出粒度，不改寫原始標註。

## 訓練映射

映射檔依 `mapping-{source_version}-to-{target_version}-{mapping_version}.json` 命名，檔內也分別記錄這三個欄位。

`fine`→`family` 的[映射檔](mapping-fine-to-family-v1.json)輸出 **40 類**，包含收攏後的情緒與其他線索，以及 `neutral`。`unknown` 保留為原始標註狀態，列入 `unmapped_sources`，不作為模型輸出。

含有任一 `unmapped_sources` 標籤的整筆資料，在套用該映射的訓練、驗證與測試中排除，不轉成全零 target 或其他標籤。原始標註、合併檔及固定切分檔保留這些紀錄。

`go` 的中文名稱沿用本專案譯名。GoEmotions 的 `neutral` 用於無法確定文本表達任何列出情緒的情況；本專案 `fine` 另將資訊不足列為 `unknown`，兩者不直接互換。

`fine`→`go` 的[映射檔](mapping-fine-to-go-v1.json)維持 Go 的 28 個輸出類別。無可靠對應的 `fine` 標籤列在 `unmapped_sources`，依上述規則排除。

`fine`→`go-compact` 的[映射檔](mapping-fine-to-go-compact-v1.json)輸出 **24 類**（含 `neutral`）。以 `go` 映射為基礎，進一步將 `annoyance` 併入 `anger`、`excitement` 併入 `joy`、`grief` 併入 `sadness`、`nervousness` 併入 `fear`。其餘來源映射與未映射標籤沿用 `go`；其中 `anxiety` 經收攏後也輸出為 `fear`，此輸出涵蓋害怕、緊張與焦慮。這是專案的精簡方案，不是 GoEmotions 官方分類，也不改動原始 fine 標註定義。

## 合併依據與輸出解讀

合併類別表示來源標籤的聯集，不表示來源概念同義。完整來源對應與輸出順序以各映射 JSON 為準；細標籤界線只在[分類定義](taxonomy-fine.md)記錄。

- joy／excitement、anger／annoyance 的標註相關，以及 grief／sadness 的模型混淆，是採用較粗輸出的參考。[GoEmotions](https://aclanthology.org/2020.acl-main.372.pdf)
- triumph 可由表達研究與 pride 區分，但現有映射仍採共同輸出。[表達研究](https://pmc.ncbi.nlm.nih.gov/articles/PMC6917997/)
- 相近強度詞可收攏成較粗類別，例如 afraid／terrified。[EmpatheticDialogues](https://aclanthology.org/P19-1534.pdf)
- GoEmotions 的 nervousness 定義涵蓋 anxiety，embarrassment 定義包含 shame；映射沿用較寬的輸出範圍。[GoEmotions](https://aclanthology.org/2020.acl-main.372.pdf)
- jealousy／envy、remorse／regret／guilt 等共同輸出，也不取消 fine 中保留的情境差異。

各映射的 target 是訓練用分類；不能因 target 名稱與某個 fine ID 相同，就只用那個 fine 標籤的狹義定義解讀全部預測。
