# 資料與標註計畫

最終任務是長文本逐句／逐發話情緒分類；先做獨立短文本基準，再比較有無上下文。所有來源的型態、原標籤、取得狀態、適用階段及限制只在[來源總表](text-source-acquisition-plan.md)維護；收集範圍見[結構、文類與主題](text-collection-scope.md)，通用判斷方式見[標註原則](../docs/target-definition.md#通用標註原則)，情緒候選見[分類表](../docs/taxonomy-map.md)。

## 來源檔案

在 `source.json` 列出 `files` 的靜態資料可用 `python3 -m data.common.download <source>` 下載或核對；例如 [GoEmotions 來源清單](sources/goemotions/source.json)記錄下載網址及 SHA-256。原始檔存於各來源的 `raw/`，不提交 Git；保存原則見[資料目錄](README.md)。網站試抓與手動取得資料的狀態也記在[來源總表](text-source-acquisition-plan.md)。原始標籤的意義因來源而異，不能直接合併；[GoEmotions 標註方法](../goemotions/METHODS.md)另有說明。

## 記錄、標註、評估

- **原文：**現成獨立文本沿用來源的每筆原文，不依句數或字數排除、拆分；第一階段的參考長度見[收集範圍](text-collection-scope.md)。篇章／討論串／對話先存完整原文，後續再切句；每筆保留來源、語言、篇章 ID、順序、說話者、回覆或分支及原始標籤。孤立短文不補造上下文。
- **新標籤：**先試標分類 v1，釐清「中性」與「資訊不足」。既有標籤保留原樣；LLM 建議另存模型、提示詞版本與建議結果，最終測試用人工確認標籤。
- **切分：**同作者、作品、篇章或討論串不跨訓練與測試。評估按語言與語域分開；英文向量相近不保證繁中反諷和語氣可遷移。[EmbeddingGemma 2 模型卡](https://ai.google.dev/gemma/docs/embeddinggemma/model_card_2)也提醒多語言表現不一定相同。
- **上下文：**同一批逐句標籤可比較「只看目標句」與「目標句＋附近文字／說話者」。不能把整篇壓成一個向量後用它預測每句；現有[短文編碼程式](../goemotions/embedding.py)還設有 512 token 截斷，上下文輸入需另設計。

## 短文本標註檔

每個資料集的標註原檔存於 `data/sources/<dataset>/annotations/short-text.jsonl`。每筆原始短文本佔一行，必填欄位為 `text`、`source`、`labels`、`taxonomy_version`、`verified`；不另設專案 ID。原檔可另填 `evidence`：簡短指出原文中支持選標的表達線索，供人類檢核。LLM 產生標籤時應填此欄；人類更改標籤時，也須同步修正或移除不再適用的依據。原檔隨標註更新並保留，沒有標註的來源不需建立空檔案。

執行 `python3 -m data.common.merge_annotations`，將各來源原檔合併為 `data/annotations/short-text.jsonl`，供訓練、檢核與分析讀取。合併檔保留五個必填欄位，以及原檔中有填寫的 `evidence`；後者供檢核，不作模型輸入。合併檔可重建，不另維護常駐 CSV。不同原檔若有完全相同的 `text` 或重複的來源記錄代號，合併會報錯；先在來源原檔決定保留哪筆，再重新合併，避免默默選用標籤。

`source` 只含 `dataset`（與 `data/sources/` 下的資料夾同名）和 `record_id`（由該來源訂出可回查原始記錄的代號）。同一原文只保留一筆標註，不合併來源。

`labels` 使用[分類 JSONL](../docs/taxonomy.jsonl)中的文字 `id`；訓練時再依固定標籤表產生數字索引。`neutral`、`unknown` 各自單獨使用，不以空陣列代替。`verified: true` 表示人類已依記錄的分類版本檢查並認可整組標籤，不代表多人共識，也不表示已認可 `evidence`；分類升版後依[版本規則](../docs/taxonomy-map.md#分類版本)決定需複核的記錄。
