# 任務資料處理

[processing.py](processing.py) 提供各任務共用的合併、移除重複與切分邏輯，各任務的 `merge.py`、`split.py` 負責讀取設定與指定輸出路徑。

## 合併與移除重複

依任務 `config.toml` 的 `datasets` 順序讀取各來源的 `annotations.jsonl` 並依序合併。合併與切分產物一律保留完整 `fine` 標籤，[分類對應](../taxonomy/taxonomy-map.md)留到訓練與評估階段才套用。

移除重複以完整 record 為單位（保留序列內重複的句子或發話），比對鍵包含 `kind`、完整有序的原文序列，以及說話者相對關係。說話者 ID 在每筆 record 內依首次出現順序重新編號（例如 `A/B/A` 與 `X/Y/X` 皆視為 `0/1/0`，`null` 維持為未知）；文字直接比對原貌，不做空白或大小寫正規化。遇到相同比對鍵時保留最早出現的一筆及其原標籤與中繼資料。

## 切分

切分優先沿用來源的 `source_split`；欄位為 `null` 或缺少時，以 `dataset:record_id` 的 SHA-256 雜湊按約 8:1:1 穩定分入 `train`、`dev`、`test`（不受輸入順序影響）。不合法的切分值會直接報錯。

每筆 record 與其所有 units 會完整留在同一個切分；若多筆 record 屬於同一作品或討論串，由來源端依[原文保留與切分原則](../data/text-collection-scope.md#原文保留與切分原則)提供一致的 `source_split`。

## 推論介面與部署打包

兩套任務各自透過 `predict.py` 的 `Predictor` 提供互動 CLI 與網站後端（[api/main.py](../api/main.py)）呼叫。[Dockerfile](../Dockerfile) 會打包短文本模型與長文本兩個模式的 `final/checkpoint.pt`；替換正式權重後，本機 API 重啟即可生效，容器部署須重新建置映像檔。

## 任務入口

- [短文本任務](short_text/README.md)（單筆整體分類）
- [長文本任務](long_text/README.md)（序列上下文分類，涵蓋文章與對話）
