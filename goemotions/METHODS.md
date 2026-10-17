# GoEmotions：標註與訓練方式，以及本專案可借鏡之處

主要來源：[GoEmotions 論文](https://aclanthology.org/2020.acl-main.372.pdf)與[官方資料及程式說明](https://github.com/google-research/google-research/blob/master/goemotions/README.md)。下文區分原研究做法與本專案的建議；原研究數字僅屬該資料集及模型，不代表新模型的預期成績。

## 樣本與分類表

- 文本是英文 Reddit 留言。研究先過濾並抽樣，保留 3–30 token 的短留言，控制長度、subreddit 與初步情緒分布；正式資料約 58k 留言。這個採樣程序改善訓練資料覆蓋，但也改變了自然分布。[論文 §3.1](https://aclanthology.org/2020.acl-main.372.pdf)
- 27 個情緒加 `Neutral` 並非一次決定。兩輪試標（約 3k、2k 筆）允許標註者提出清單外類別；研究者刪去不常被選、難以與其他類區分或難從文字辨識的類別，加入常被提出的類別。[論文附錄 B](https://aclanthology.org/2020.acl-main.372.pdf)
- 每個標籤有文字定義和少量例子，標註目標是**作者在文字中表達的情緒**。可選多個，但只選有把握的。介面按情緒大類排列標籤，部分附 emoji 輔助理解；emoji 並不是訓練答案。[論文 §3.3、附錄 A](https://aclanthology.org/2020.acl-main.372.pdf)

## 多人標註與兩層資料

- 每則留言先由 3 人獨立標註；若沒有至少一個共同情緒，再加 2 人。可以標「很難判斷」而不選情緒。標註者看不到作者、subreddit 等額外背景。[論文 §3.3](https://aclanthology.org/2020.acl-main.372.pdf)
- 原始 CSV 是**每位標註者各一列**，保留 `rater_id`、逐類 0/1、`example_very_unclear`，也保留留言 `id`、`parent_id` 等來源欄位；官方另發布精簡訓練 TSV。[官方 README](https://github.com/google-research/google-research/blob/master/goemotions/README.md)
- 訓練版只保留**至少兩人選到的標籤**，並刪去沒有任何保留標籤的留言，成為 54,263 筆；分成 train 43,410、dev 5,426、test 5,427。約 94% 的原始例子有至少一個標籤得到兩人共識，這**不表示所有標籤都一致**。有分歧的原始資料仍被公開，沒有永久丟棄。[論文 §3.3、§5.1](https://aclanthology.org/2020.acl-main.372.pdf)、[官方 README](https://github.com/google-research/google-research/blob/master/goemotions/README.md)

## 訓練與結果

- 原論文對預訓練 BERT-base **整體微調**，加全連接輸出層，以 sigmoid cross entropy 做多標籤分類。論文採 80/10/10 隨機切分，batch size 16、learning rate 5e-5，約 4 epochs；更多輪次會過擬合。[論文 §5](https://aclanthology.org/2020.acl-main.372.pdf)
- 27 情緒加中性類別的 macro F1 約 **0.46**；粗略合併成六類情緒加中性時約 **0.64**。罕見且較隱含的類別，如 `relief`，表現遠低於明顯詞彙提示的類別。這些數字不能直接轉用到凍結 EmbeddingGemma 2 + 小分類頭的設定。[論文 §5.4](https://aclanthology.org/2020.acl-main.372.pdf)

## 可借鏡的做法

1. **先試標，再定標籤。**用少量繁中短評與對話，讓標註者／LLM 記錄「既有標籤都不合適」的情形。比較類別的出現率、混淆與可辨識性，再固定正式標籤及版本。
2. **把 `neutral` 與 `insufficient_context` 分開。**GoEmotions 對「沒有把握是哪種情緒」允許選 Neutral，另設難判斷標記；角色表情任務更需要明確區分「確實沒有明顯情緒」和「缺聲音或上下文」。
3. **保留每一次標註和分歧。**原始標籤、LLM 建議、不同人工標註者及最終裁決分別存放；訓練可先選高共識資料，分歧資料可成為複核或專項測試樣本。
4. **對話提供上下文與說話者。**GoEmotions 標註時刻意只呈現單則留言，因此適合作短文本基準，不是未來上下文模型的直接標註範本。官方原始檔有 `parent_id`，但本地下載檔中只有少量父留言同時被抽到，不能當成完整對話資料。
5. **訓練與評估分開處理類別比例。**可對稀少類別加強取樣或複核；評估集仍應保留預期使用時的分布，並逐類報告指標。對長文本按篇章或作品切分，避免相鄰句跨集合。
