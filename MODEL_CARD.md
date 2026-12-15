# EmotionSense 模型說明

本文件說明 EmotionSense 三個情緒分類模型的組成、訓練資料來源、使用限制與已知偏差。

本專案程式碼採 [MIT License](LICENSE)，但不涵蓋模型權重與原始語料。已訓練模型與線上展示網站限用於**研究與非商業展示**。

## 模型概覽

三個分類模型皆以 `go-compact` v2 為輸出分類體系（定義見[訓練分類對應](taxonomy/taxonomy-map.md)），並共用 768 維嵌入模型 [`google/embeddinggemma-2`](https://huggingface.co/google/embeddinggemma-2)：

| 模型                 | 架構                | 訓練資料                            | 任務說明                               |
| -------------------- | ------------------- | ----------------------------------- | -------------------------------------- |
| `short_text`（短句） | MLP 分類器          | GoEmotions                          | 單則短文本整體多標籤分類               |
| `article`（文章）    | Transformer Encoder | Blog-1K、GoEmotions                 | 結合全文上下文逐句分類                 |
| `dialogue`（對話）   | Transformer Encoder | DailyDialog、GoEmotions、EmoryNLP   | 結合對話上下文與說話者關係逐筆發言分類 |

瀏覽器端編碼模式由使用者瀏覽器直接自 [`litert-community/embeddinggemma-2-text-270m-litert-lm`](https://huggingface.co/litert-community/embeddinggemma-2-text-270m-litert-lm) 載入 LiteRT 模型。

## 訓練資料與授權限制

本儲存庫不含原始語料與模型權重。各資料來源與使用限制如下（完整資料清單見[文本資料來源總表](data/text-source-acquisition-plan.md)）：

| 來源                                                                                    | 來源類型               | 標註方式     | 授權與使用條件                                                           |
| --------------------------------------------------------------------------------------- | ---------------------- | ------------ | ------------------------------------------------------------------------ |
| [GoEmotions](https://github.com/google-research/google-research/tree/master/goemotions) | 英文 Reddit 留言       | 原標籤映射   | Apache-2.0                                                               |
| [DailyDialog](https://aclanthology.org/I17-1099/)                                       | 英文日常雙人對話       | LLM 重新標註 | CC BY-NC-SA 4.0（限非商業使用）                                          |
| [EmoryNLP](https://github.com/emorynlp/emotion-detection)                               | 英文影集《六人行》對話 | LLM 重新標註 | GitHub 標示 Apache-2.0，原文為影集台詞，限研究與非商業使用               |
| [Blog-1K](https://zenodo.org/records/7455623)                                           | 英文部落格文章         | LLM 標註     | 發布頁標示 ISC，原文為公開部落格貼文且無個別商用授權，限研究與非商業使用 |

- **相依模型條款**：`google/embeddinggemma-2` 受 [Gemma Terms of Use](https://ai.google.dev/gemma/terms) 規範。
- **LLM 合成標註**：DailyDialog、EmoryNLP 與 Blog-1K 的分類標籤由 OpenAI 模型經 `codex` CLI 批次生成（流程見[標註與整合](data/annotation/README.md)），受 OpenAI 使用條款規範（不得用於開發與其競爭的模型）。

## 已知限制與偏差

- **語言與評估範圍**：訓練與測試資料皆為英文語料，沒有繁體中文測試集。繁體中文推論依賴 `EmbeddingGemma 2` 的零樣本跨語言遷移能力，可能出現誤判。
- **LLM 標註偏差**：文章與對話的訓練與測試標籤皆為 LLM 生成，尚未經過人工校對，模型可能繼承生成模型的系統性偏好與標註誤差。
- **語域與類別分布**：語料主要來自英文社群留言、個人部落格與影集／日常對話，跨至正式文件、新聞或專業領域時準確度會下降。少數低頻情緒類別因樣本較少，召回率偏低。
- **非適用場景**：本模型僅供情緒分析研究與展示，不適用於心理評估、醫療診斷、內容審核裁決或任何高風險個人決策。

## 來源引用

- GoEmotions：Demszky et al. (2020), _GoEmotions: A Dataset of Fine-Grained Emotions_, ACL 2020. https://github.com/google-research/google-research/tree/master/goemotions
- DailyDialog：Li et al. (2017), _DailyDialog: A Manually Labelled Multi-turn Dialogue Dataset_, IJCNLP 2017. https://aclanthology.org/I17-1099/
- EmoryNLP：Zahiri & Choi (2018), _Emotion Detection on TV Show Transcripts with Sequence-based Convolutional Neural Networks_, AAAI-18 Workshop. https://github.com/emorynlp/emotion-detection
- Blog-1K：Haining Wang (2022), _Blog-1K (Version 1.1)_, Zenodo. https://doi.org/10.5281/zenodo.7455623
