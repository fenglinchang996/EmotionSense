# 說話者資訊的模型設計參考

本文整理文章與對話共用上下文模型時，加入說話者資訊的候選做法。現行模型與操作方式見 [README](README.md#模型與評估)。

## 方向與範圍

- `speaker_bias` 採用 T5 式可訓練關係偏置，沿用標準 PyTorch Encoder，並停用下方記錄有問題的推論快速路徑。
- DialogXL 式 head mask 與三個 Transformer 分支保留為後續候選方向。
- DSM 保留作研究參考，不列入這一輪實作方向。
- 文章在這組設計中視為單一敘述者，不額外辨識引述或角色對白。單個 unit 也作為單一敘述者的輸入。

這些方案使用同一筆輸入內的說話者關係，不替每位真實人物建立向量。資料欄位與 unit 定義沿用[共用序列格式](../../data/sequence-format.md)。

對每一對 unit，依 speaker ID 判斷是否為同一人。例如 `A₁ → B₁ → C₁ → A₂` 中，對 `A₂` 而言，`A₁` 屬於同一人，`B₁`、`C₁` 屬於不同人。人數增加不會增加關係類別或模型分支。「不同人」保留各 unit 的文字，但不再為 B、C 分別建立角色專屬參數。

## 1. DialogXL 式 head mask

在同一個 Transformer 中，讓不同 attention head 關注不同範圍：

| head 類型 | 可參考的內容 |
| --- | --- |
| 全部上下文 | 所有有效 unit |
| 鄰近上下文 | 指定範圍內的 unit |
| 同一位說話者 | 與當前 unit 相同說話者的 unit |
| 不同說話者 | 其他說話者的 unit |

透過 mask 指定可以參考的位置，再由 attention 決定這些位置的權重。這項 mask 機制本身不增加說話者向量或可訓練參數。

候選方案借用 DialogXL 的 head 分工概念，沿用本任務的 unit 向量與完整上下文，不搬入論文整套 XLNet 與歷史記憶機制。論文的 Figure 3 說明四類 attention，Table 4 則直接比較這種做法與說話者向量。[DialogXL: All-in-One XLNet for Multi-Party Conversation Emotion Recognition，AAAI 2021](https://cdn.aaai.org/ojs/17625/17625-13-21119-1-2-20210518.pdf)

這個方案的主要設計選擇是各類 head 的數量與鄰近範圍。文章、單個 unit 等沒有其他說話者的情況，需依下方的空關係處理原則安排 mask。

## 2. 三個 Transformer 分支

建立三個各有獨立參數的 Transformer Encoder，分別處理全部上下文、同一位說話者、不同說話者的上下文，再融合各 unit 的三份表示並分類。

三個分支代表三種上下文，不代表三位說話者，因此同樣支援多人對話。相較於 head mask 在同一層內分工，這個方案讓整個 Encoder 分支分工，概念直覺，但增加參數、運算量與融合模組。

參考研究使用三種 mask、三個獨立 Transformer 區塊與 attention 融合說話者相關資訊。[A Hierarchical Transformer with Speaker Modeling for Emotion Recognition in Conversation，2020](https://arxiv.org/abs/2012.14781)

文章的全部上下文與同一人分支會看到相同範圍，但因為參數獨立，輸出不必相同。不同人分支則需要處理空關係。

## 3. T5 式可訓練關係偏置

保留所有有效 unit 之間的 attention，依說話者關係，在 softmax 前的分數加入可訓練偏置：

```text
調整後分數 = 原本的 attention 分數 + 關係偏置
關係偏置 = 同一人偏置，或不同人偏置
```

各 head 可以學習不同偏好。偏置是隨模型訓練更新的參數，同一個 head 對同一類關係使用相同數值，不依當次文字內容另外計算。不同說話者仍可互相參考，不會被 mask 排除。

T5 原本依相對位置查出可訓練純量，加入 attention 分數。本方案借用這項機制，將查詢依據改成說話者關係，並保留現有位置編碼。[Exploring the Limits of Transfer Learning with a Unified Text-to-Text Transformer，JMLR 2020，§2.1](https://www.jmlr.org/papers/volume21/20-074/20-074.pdf)

文章的所有有效 unit 都屬於同一人，因此同一列 attention 分數加上相同偏置，經 softmax 後會抵消。單個 unit 也相同，兩者自然沿用原本依語意與位置計算 attention 的方式。

這個方案不需分配 head 的工作，也不需增加 Encoder 分支，是三個候選方案中改動最少的版本。

## 4. DSM：依內容計算關係偏置

DSM 同樣區分同一位說話者與不同說話者，但偏置還取決於當層的 query、key，因此同一種關係可以隨文字內容產生不同偏置。

論文提供兩種計算方式：將 query、key 串接後做線性計算，或透過可訓練矩陣做雙線性計算，最後產生純量修正 attention 分數。其實驗任務為對話關係抽取。[Enhancing dialogue relation extraction ability by incorporating the dialogue structure into the PLM-based encoder，JUSTC 2026，§3.4](https://just.ustc.edu.cn/article/doi/10.52396/JUSTC-2024-0009?viewType=HTML)

它保留 Transformer 主體，但需要進入各層 attention 內部取得 query、key。文章即使全部屬於同一人，偏置仍會隨內容變化，不具有前一方案的抵消性質。

## PyTorch 元件與改動範圍

前三種候選方案都能使用現成的 `nn.TransformerEncoder` 與 `nn.TransformerEncoderLayer`，不需要從頭撰寫 Transformer。

| 方案 | 可沿用的元件 | 需自行組合的部分 |
| --- | --- | --- |
| DialogXL 式 head mask | 一組標準 Encoder | 為各 head 產生 mask、分配 head 類型 |
| 三個 Transformer 分支 | 三組標準 Encoder | 各分支的 mask、輸出融合與分類 |
| 可訓練關係偏置 | 一組標準 Encoder | 關係偏置參數與浮點 mask |
| DSM | PyTorch 的線性層、正規化、attention 等底層元件 | 自訂 attention 模組或 Encoder layer，在內部依 query、key 計算偏置 |

`TransformerEncoder.forward(mask=...)` 會將 mask 傳入各層，底層 `MultiheadAttention` 支援布林與浮點 mask。布林 mask 的 `True` 表示禁止參考，浮點 mask 則加到 softmax 前的分數。形狀 `(batch_size × nhead, unit_count, unit_count)` 可分別指定每筆輸入、每個 head 的關係。[TransformerEncoder 文件](https://docs.pytorch.org/docs/2.14/generated/torch.nn.TransformerEncoder.html)、[MultiheadAttention 文件](https://docs.pytorch.org/docs/2.14/generated/torch.nn.MultiheadAttention.html)

可訓練關係偏置最簡版本跨 Encoder 層共用同一組偏置。若之後希望各層有自己的偏置，可用 `ModuleList` 串接現成的 `TransformerEncoderLayer`，逐層傳入不同 mask，仍不必重寫 attention。

### 空關係與 padding

- 使用浮點關係偏置時，padding mask 也使用浮點形式，有效位置為 `0`，padding 為 `-inf`，避免兩種 mask 型別不一致。
- 硬式 mask 合併 padding 後，需確保送進 attention 的每一列仍有可參考位置。文章、單個 unit 的「不同人」關係為空，不能直接留下整列禁止參考的 mask。
- 空關係可以保留自己作為退路，或在三分支方案中停用該分支並提供零表示。這是採用 head mask 或三分支方案時需要明確選定的行為。

### 本機介面驗證

2026-11-17 使用專案環境的 PyTorch 2.14.1，在 CPU 上以小型隨機輸入驗證：

- 三種候選方案都能以標準 Encoder 完成前向與反向傳播。
- 關係偏置可取得非零梯度，三分支融合層也可參與訓練。
- 輸入涵蓋雙人、三人、單一敘述者、單個 unit 與 padding。
- 在 dropout 關閉、停用 MHA fast path 時，訓練與推論結果一致。
- 單一敘述者與單個 unit 的純量關係偏置，與未加偏置的輸出一致。

### 推論快速路徑與版本驗證

推論快速路徑（MHA fast path）會在符合 `eval()`、不計算梯度等條件時，將 Encoder layer 交給專門的底層融合實作，減少呼叫與中間處理成本。一般訓練不走這條路徑。[TransformerEncoderLayer 文件](https://docs.pytorch.org/docs/2.15/generated/torch.nn.TransformerEncoderLayer.html)

2026-11-17 在本機 CPU 上，分別使用專案的 PyTorch 2.14.1 與隔離環境的 2.15.0 執行相同重現測試。模型使用 `eval()` 與 `inference_mode()`，浮點關係偏置為同一人 `0.2`、不同人 `-0.1`。結果如下：

| 測試 | PyTorch 2.14.1 | PyTorch 2.15.0 |
| --- | --- | --- |
| 開啟快速路徑，不提供關係 mask | 正常 | 正常 |
| 開啟快速路徑，使用布林關係 mask | 正常 | 正常 |
| 開啟快速路徑，使用非零浮點關係偏置 | 出現 NaN | 出現 NaN |
| 停用快速路徑，使用非零浮點關係偏置 | 正常 | 正常 |

因此，升級至 2.15.0 仍無法解決這個問題。實作關係偏置時，透過 `torch.backends.mha.set_fastpath_enabled(False)` 停用快速路徑，繼續使用標準 Encoder。版本比較只在隔離環境執行，未調整專案依賴。

停用這條路徑不等於關閉所有最佳化。本機 profiler 確認，停用後仍使用 `scaled_dot_product_attention`，實際核心為 `aten::_scaled_dot_product_flash_attention_for_cpu`。

### 停用快速路徑的效能影響

同日以 PyTorch 2.14.1 測量，環境為 macOS 27.2.1、ARM64 CPU、5 threads。Encoder 使用 768 維、4 heads、2 層、前饋維度 3072、GELU，每次輸入一筆資料。以隨機 FP32 向量、關閉 dropout 與 `inference_mode()` 執行，使用 `torch.utils.benchmark.Timer.blocked_autorange` 測量，每組至少 0.4 秒，取耗時中位數。

為單獨衡量開關影響，兩邊都使用未加入說話者關係偏置的相同 Encoder，並傳入全為有效位置的 padding mask。測量不包含 EmbeddingGemma 產生語意向量的時間。

| unit 數量 | 開啟快速路徑 | 停用快速路徑 | 停用後耗時變化 |
| ---: | ---: | ---: | ---: |
| 1 | 0.988 ms | 1.010 ms | +2.1% |
| 8 | 3.475 ms | 3.560 ms | +2.5% |
| 32 | 2.965 ms | 3.100 ms | +4.6% |
| 128 | 5.685 ms | 5.617 ms | −1.2% |

這組測量的絕對差距不到 0.14 ms，停用前後輸出一致。以目前模型尺寸與這組 CPU 測試結果，保留標準 Encoder、停用快速路徑的效能成本很小。
