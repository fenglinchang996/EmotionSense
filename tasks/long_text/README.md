# 長文本情緒辨識（文章與對話）

以完整文章或對話為上下文，逐句或逐發話輸出多標籤情緒預測。

文章（`article`）與對話（`dialogue`）共用同一組模組指令，透過位置參數 `<mode>` 選擇 [config.toml](config.toml) 中對應的設定區塊、資料與產物目錄（目前兩個模式皆已配置於 `config.toml`）。

## 資料流程

`來源 annotations → merge → long-text.full.jsonl → split → train／dev／test`

輸入來源由 `<mode>.data.datasets` 指定（例如 `[dialogue.data]` 與 `[article.data]`），合併、去重與切分規則見[任務資料處理](../README.md)。產物存於 `tasks/long_text/annotations/<mode>/`（不提交 Git）：

```text
annotations/<mode>/
├── long-text.full.jsonl
└── splits/
    ├── long-text.train.jsonl
    ├── long-text.dev.jsonl
    └── long-text.test.jsonl
```

來源標註或 `datasets` 更新後，在專案根目錄依序執行（文章模式將 `dialogue` 換成 `article`）：

```bash
uv run python -m tasks.long_text.merge dialogue
uv run python -m tasks.long_text.split dialogue
```

訓練階段另支援透過 `<mode>.data.sample_rates` 依來源調整 `train`／`dev` 的抽樣比例（按 unit 總數比例以 `train.seed` 固定抽樣）。

## 模型與評估

每個 unit 先取得嵌入向量，經 `LayerNorm` 後送入 Transformer Encoder 與分類頭。各模式由 `model_type` 選擇架構：

| `model_type` | 說明 |
| --- | --- |
| `baseline` | 標準序列分類器，不使用說話者資訊（目前用於 `article`）。 |
| `speaker_bias` | 在每層、每個 attention head 額外學習「同說話者其他發話」與「不同說話者發話」的關係偏置，自身位置固定為 `0`（目前用於 `dialogue`；設計與實作細節見[說話者資訊的模型設計參考](speaker-modeling.md#3-t5-式可訓練關係偏置)）。 |

兩種架構皆可透過 `<mode>.model` 設定位置資訊：

- **絕對位置編碼（`use_position_encoding`、`position_scale`）**：在 `LayerNorm(語意向量)` 後加上 `position_scale × sin/cos` 位置向量，其中 `position_scale` 為可訓練純量。
- **相對位置偏置（`use_position_bias`、`relative_position_max_distance`）**：每層、每個 attention head 各自學習相對距離偏置（截斷至 `±max_distance`，自身距離 `0` 固定為 `0`），加入 softmax 前的 attention 分數。
- **說話者輸入**：`dialogue` 每個 unit 必須有非空 `speaker_id`，在每筆 record 內依首次出現順序轉成整數；`article` 與 `short_text` 的 `speaker_id` 固定為 `null`，在模型內轉為全 `0`。

訓練與評估逐 unit 套用[分類對應](../../taxonomy/taxonomy-map.md)（合併檔與切分檔仍保留完整 `fine` 標籤）。對應後無剩餘目標標籤的 unit 會由 `target_mask` 排除在 loss 與指標計算外，但其文字向量仍保留作為前後文上下文。

```bash
uv run python -m tasks.long_text.train dialogue
uv run python -m tasks.long_text.evaluate dialogue
uv run python -m tasks.long_text.predict dialogue
```

## 模型保存與選用

每次訓練會在 `artifacts/long_text/<mode>/models/<timestamp>/` 建立獨立目錄，按最佳 dev loss 更新權重：

```text
artifacts/long_text/<mode>/models/<model_id>/
├── checkpoint.pt
├── metadata.json
├── history.json
└── evaluation-<timestamp>.json
```

| 檔案 | 內容 |
| --- | --- |
| `checkpoint.pt` | 最佳輪次的模型權重、模型與訓練設定、完整分類對應、資料 metadata、epoch 與 dev loss。 |
| `metadata.json` | 與最佳 checkpoint 同步寫出，包含除權重外的全部資訊，方便直接檢視與比對。 |
| `history.json` | 每輪的 `epoch`、`train_loss` 與 `dev_loss`。 |
| `evaluation-<timestamp>.json` | 執行 `evaluate` 後產生，保存當次評估設定、權重雜湊、資料指紋與指標。若同目錄已有完全相同 `metadata` 的評估檔則直接覆寫，更換設定（如切分、來源或門檻）時另存新檔。 |

評估與推論設定相對於所選模式（例如 `[dialogue.evaluate]`、`[dialogue.predict]`）：

| 設定 | 用途 |
| --- | --- |
| `evaluate.checkpoint` | 欲評估的 checkpoint 路徑（相對於專案根目錄），評估結果會寫回該模型目錄。 |
| `evaluate.split`、`evaluate.threshold` | 評估切分與分類門檻。 |
| `evaluate.dataset` | 留空評估整個切分，填入來源名稱則僅評估該資料集。 |
| `evaluate.use_context` | `true` 以完整序列評估；`false` 拆成單一 unit 進行無上下文對照評估。 |
| `predict.checkpoint`、`predict.threshold` | CLI 與網站 API 載入的權重路徑與 CLI 顯示門檻。 |

Checkpoint 保存訓練時的完整分類對應與 `train`／`dev` 切分指紋（`data_metadata.split_sha256`），評估時會核對分類對應是否一致，並記錄當次評估切分的指紋。

`predict.checkpoint` 固定指向 `artifacts/long_text/<mode>/final/checkpoint.pt`。選定正式模型後，手動複製 `checkpoint.pt` 與 `metadata.json` 到 `final/`（訓練不會自動覆蓋 `final/`）：

```bash
mkdir -p artifacts/long_text/dialogue/final
cp artifacts/long_text/dialogue/models/<model_id>/{checkpoint.pt,metadata.json} artifacts/long_text/dialogue/final/
```

[Dockerfile](../../Dockerfile) 會將短文本模型，以及 `article` 與 `dialogue` 的 `final/checkpoint.pt` 一併打包進映像檔。替換權重後，本機 API 重啟即可生效，容器部署則需重新建置映像檔。

## 向量快取與推論介面

向量快取存於 `artifacts/long_text/<mode>/vectors/long_text_{train,dev,test}_vectors.pt`，以文本內容、順序、序列邊界與編碼器設定驗證有效性；快取缺失或過期時自動重新計算並覆寫。

推論透過 `Predictor(load_config("<mode>"))` 載入 checkpoint 與對應的標籤順序，呼叫介面為 `predictor.predict(texts, speakers=...)`：

- `texts` 為字串清單（每個元素為一個 unit），空清單直接回傳 `[]`。
- `speakers` 為可選的字串清單；省略時視為單一敘述者，提供時長度須與 `texts` 一致且不得含 `None`。
- 互動 CLI（`tasks.long_text.predict`）採純文字逐行輸入；網站後端（[api/main.py](../../api/main.py)）啟動時同時載入 `snippet`、`article` 與 `dialogue` 三個 Predictor，其中 `/api/v1/dialogue/predict` 直接接收 `texts` 與 `speakers`。

## 相關文件

- [說話者資訊的模型設計參考](speaker-modeling.md)
- [共用序列格式](../../data/sequence-format.md)
- [標註與整合流程](../../data/annotation/README.md)
- 來源說明：[DailyDialog](../../data/sources/dailydialog/README.md)、[EmoryNLP](../../data/sources/emorynlp/README.md)、[Blog-1K](../../data/sources/blog1k/README.md)、[GoEmotions](../../data/sources/goemotions/README.md)
