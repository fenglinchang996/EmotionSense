# 說話者資訊的模型設計參考

本文整理在上下文序列模型中加入說話者資訊的四種設計方案，以及現行 `speaker_bias` 實作所依據的 PyTorch 行為與效能驗證。現行模型配置與操作見 [README](README.md#模型與評估)。

## 採用現況與設計前提

- **現行方案**：`speaker_bias` 採用 **T5 式可訓練關係偏置**（逐層、逐 head 獨立參數），以標準 PyTorch `TransformerEncoder` 實作，並於 [model.py](model.py) 停用 MHA fast path（見下方 NaN 驗證）。
- **其他候選**：DialogXL 式 head mask 與三分支 Transformer 保留為後續擴充選項；DSM 保留作為文獻參考。
- **說話者表示**：僅使用同一筆輸入內的說話者相對關係，不為特定人物建立專屬向量；人數增加不會增加關係類別或模型分支。文章與短文本輸入視為單一敘述者（全員同說話者）。資料欄位定義見[共用序列格式](../../data/sequence-format.md)。

舉例來說，對話 `A₁ → B₁ → C₁ → A₂` 中，對 `A₂` 而言 `A₁` 為同一人，`B₁`、`C₁` 皆歸為不同人，模型透過各 unit 的文字內容區分具體語境，不另外維護角色參數。

## 1. DialogXL 式 head mask

在同一個 Transformer 內，透過 attention mask 讓不同 head 各自關注不同範圍：

| head 類型 | 可參考位置 |
| --- | --- |
| 全部上下文 | 所有有效 unit |
| 鄰近上下文 | 指定距離內的 unit |
| 同一位說話者 | 與當前 unit 相同說話者的 unit |
| 不同說話者 | 其他說話者的 unit |

此機制借用 DialogXL 的 head 分工概念，不需額外引入說話者參數，主要設計選擇是各類 head 的數量與鄰近範圍。參考論文：[DialogXL: All-in-One XLNet for Multi-Party Conversation Emotion Recognition（AAAI 2021）](https://cdn.aaai.org/ojs/17625/17625-13-21119-1-2-20210518.pdf)（Figure 3、Table 4）。

## 2. 三個 Transformer 分支

建立三組參數獨立的 Transformer Encoder，分別處理「全部上下文」、「同一位說話者」與「不同說話者」的上下文，再將三份輸出融合後分類。

三個分支對應三種上下文關係（支援任意多人對話），概念直覺，但參數、運算量與融合模組成本較高。參考論文：[A Hierarchical Transformer with Speaker Modeling for Emotion Recognition in Conversation（2020）](https://arxiv.org/abs/2012.14781)。

## 3. T5 式可訓練關係偏置

保留所有有效 unit 之間的完整 attention，依說話者關係在 softmax 前加上可訓練的純量偏置：

```text
調整後分數 = 原本的 attention 分數 + 關係偏置
關係偏置 = 自身（固定 0）｜同一人偏置｜不同人偏置
```

現行 `SpeakerBiasClassifier` 為每一層、每一個 head 各自學習一組 `[同一人, 不同人]` 偏置（形狀 `(num_layers, nhead, 2)`），並可與相對位置偏置相加後傳入 `TransformerEncoderLayer`。

這個做法借用 T5 的可訓練相對位置偏置機制（[JMLR 2020，§2.1](https://www.jmlr.org/papers/volume21/20-074/20-074.pdf)）：不同說話者仍可互相參考而不被硬性遮蔽，在單一敘述者（文章）或單一 unit（短文本）情境下，同一列加上相同偏置後經 softmax 亦會自然抵消，是改動最小、最穩定的做法。

## 4. DSM：依內容計算關係偏置

DSM 同樣區分同一人與不同人，但偏置由當層的 query 與 key 動態計算（串接線性層或雙線性矩陣），使相同關係能隨內容改變權重。此方案需深入各層自訂 attention 模組，改動幅度較大。參考論文：[Enhancing dialogue relation extraction ability by incorporating the dialogue structure into the PLM-based encoder（JUSTC 2026，§3.4）](https://just.ustc.edu.cn/article/doi/10.52396/JUSTC-2024-0009?viewType=HTML)。

## PyTorch 元件與實作細節

前三種方案皆可直接沿用 PyTorch 內建的 `nn.TransformerEncoder` 與 `nn.TransformerEncoderLayer`：

| 方案 | 可沿用元件 | 需額外實作 |
| --- | --- | --- |
| DialogXL 式 head mask | 一組標準 Encoder | 各 head 的布林 mask 與分工設定 |
| 三個 Transformer 分支 | 三組標準 Encoder | 各分支 mask 與輸出融合模組 |
| 可訓練關係偏置（現行） | 一組標準 Encoder（逐層呼叫 `encoder.layers`） | 逐層逐 head 關係偏置與浮點 attention mask |
| DSM | 線性層、LayerNorm 等底層元件 | 自訂 attention 模組以取得 query／key |

底層 `MultiheadAttention` 支援形狀 `(batch_size × nhead, unit_count, unit_count)` 的 mask：布林 mask 以 `True` 禁止參考，浮點 mask 則直接加到 softmax 前的分數（見 [TransformerEncoder](https://docs.pytorch.org/docs/2.14/generated/torch.nn.TransformerEncoder.html) 與 [MultiheadAttention](https://docs.pytorch.org/docs/2.14/generated/torch.nn.MultiheadAttention.html) 文件）。現行實作逐層呼叫 `encoder.layers`，因此可替每層傳入各自的偏置矩陣而無需重寫 attention。

### 空關係與 padding 處理

- 使用浮點偏置時，padding mask 同步轉為浮點（有效位置 `0`、padding `-inf`），避免混合布林與浮點 mask。
- 若未來採用硬式布林 mask（head mask 或三分支），文章與單一 unit 的「不同人」關係為空，須避免整列全為禁止參考（可保留自身作為退路，或在三分支中以零向量停用該分支）。

## PyTorch MHA Fast Path 問題與效能驗證

PyTorch 的 MHA 推論快速路徑（fast path）會在 `eval()` 且不計算梯度時切換到底層融合實作（[TransformerEncoderLayer 文件](https://docs.pytorch.org/docs/2.15/generated/torch.nn.TransformerEncoderLayer.html)）。

2026-11-17 於本機 CPU 分別測試 PyTorch 2.14.1 與 2.15.0（`eval()` + `inference_mode()`，浮點偏置為同一人 `0.2`、不同人 `-0.1`），結果如下：

| 測試條件 | PyTorch 2.14.1 | PyTorch 2.15.0 |
| --- | --- | --- |
| 開啟 fast path，無關係 mask | 正常 | 正常 |
| 開啟 fast path，布林關係 mask | 正常 | 正常 |
| 開啟 fast path，非零浮點關係偏置 | **出現 NaN** | **出現 NaN** |
| 停用 fast path，非零浮點關係偏置 | 正常 | 正常 |

因此 [model.py](model.py) 透過 `torch.backends.mha.set_fastpath_enabled(False)` 停用快速路徑（停用後 profiler 顯示底層仍會呼叫 `aten::_scaled_dot_product_flash_attention_for_cpu`）。

同日於 macOS 27.2.1（ARM64 CPU、5 threads、PyTorch 2.14.1）以 768 維、4 heads、2 層 Encoder 實測停用 fast path 的推論耗時中位數（不含 EmbeddingGemma 編碼時間）：

| unit 數量 | 開啟 fast path | 停用 fast path | 耗時變化 |
| ---: | ---: | ---: | ---: |
| 1 | 0.988 ms | 1.010 ms | +2.1% |
| 8 | 3.475 ms | 3.560 ms | +2.5% |
| 32 | 2.965 ms | 3.100 ms | +4.6% |
| 128 | 5.685 ms | 5.617 ms | −1.2% |

絕對差距在 0.14 ms 以內且輸出一致，停用 fast path 的額外成本極低。
