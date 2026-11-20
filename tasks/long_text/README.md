# 長文本與多輪對話情緒辨識

以完整文章或對話為上下文，逐句或逐發言輸出多標籤結果。

## 資料流程

`來源 annotations → merge → long-text.full.jsonl → split → train／dev／test`

輸入由 [config.toml](config.toml) 的 `[data] datasets` 指定，訓練答案使用 `units[].labels`。合併、去重與切分規則見[任務資料處理](../README.md)。

產物位於 `tasks/long_text/annotations/`：

```text
annotations/
├── long-text.full.jsonl
└── splits/
    ├── long-text.train.jsonl
    ├── long-text.dev.jsonl
    └── long-text.test.jsonl
```

來源標註或 `config.toml` 的 `datasets` 更新後，在專案根目錄依序執行：

```bash
uv run python -m tasks.long_text.merge
uv run python -m tasks.long_text.split
```

## 模型與評估

[config.toml](config.toml) 管理 mapping、模型、訓練與評估設定。每個 unit 先取得句向量，再依序經位置編碼與 Transformer 分類。最上層的 `model_type` 選擇模型，兩種模型共用資料處理、訓練、評估與預測流程：

| `model_type` | 說話者資訊 |
| --- | --- |
| `baseline` | 不使用說話者資訊。 |
| `speaker_bias` | 每個 attention head 學習一個同說話者偏置，不同說話者偏置固定為 `0`，跨 Encoder 層共用。設計原理見[可訓練關係偏置](speaker-modeling.md#3-t5-式可訓練關係偏置)。 |

兩種模型都使用 `LayerNorm(語意向量) + position_scale × sin/cos 位置向量`。位置係數是單一可訓練純量，所有位置與維度共用。`model.position_scale` 設定訓練初始值；訓練後的值隨模型權重保存，載入時使用已學到的值。位置係數調整輸入向量，說話者偏置調整 attention 分數，兩者數值不代表同一尺度的影響力。

對話的每個 unit 必須提供非空值的 `speaker_id`，遇到 `null` 就報錯。文章與單句要求 `speaker_id` 為 `null`，在模型內轉成全 `0` 的說話者編號。對話 ID 依每筆 record 內首次出現的順序轉成整數，tensor 在 Dataset、訓練迴圈與模型之間以 `speakers` 傳遞。

訓練與評估逐發言套用[分類對應](../../taxonomy/taxonomy-map.md)，只對應方案納入的來源標籤。沒有剩餘標籤的發言不參與 loss 與評估，文字仍保留作為上下文。全零 target 僅作為無答案的占位值，不視為所有類別皆為負例。原始標註、合併檔與切分檔保留完整 fine 標籤。

```bash
uv run python -m tasks.long_text.train
uv run python -m tasks.long_text.evaluate
uv run python -m tasks.long_text.predict
```

訓練按 dev loss 保存最佳 epoch。`model_type`、`taxonomy.mapping` 與 `train.use_pos_weight` 決定模型檔名：未加權 go-compact 分別使用 `artifacts/long_text_baseline_go_compact.pt` 與 `artifacts/long_text_speaker_bias_go_compact.pt`；啟用加權會改選 `_weighted.pt`。相同模型種類、mapping 與加權設定使用同名模型，即使調整位置係數初始值也會覆寫。選定模型不存在時不改讀其他模型。

向量快取位於 `artifacts/long_text_{train,dev,test}_vectors.pt`，以文本內容、順序、序列邊界與編碼器設定檢查有效性。train 準備 train／dev 向量，evaluate 準備 `evaluate.split` 選擇的切分向量。快取有效時直接讀取，缺少或 metadata 不符時重新計算並覆寫同一檔案。評估使用 checkpoint 的 embedding 設定。

Checkpoint 的 `model_type` 與 `model_config` 用於還原模型架構，`mapping` 保存訓練時的完整分類對應與輸出標籤順序，`data_metadata.split_sha256` 保存 train／dev 切分檔案的指紋。評估會核對完整分類對應，切分指紋只供追溯。推論從 checkpoint 的 `mapping` 取得標籤順序。標註 run 資訊保留在 annotations。

`evaluate.split` 選擇 dev 或 test。互動預測與評估共用 `evaluate.threshold`。predict 每個非空行是一個 unit，未提供說話者時視為單一敘述者。程式呼叫可透過 `predictor.predict(text, speaker_ids=["A", "B", "A"])` 提供對話 ID，數量須與非空行一致，且不能含 `None`。空白文本直接回傳空結果。互動 CLI 與網站目前使用純文字介面。

## 相關文件

- [說話者資訊的模型設計參考](speaker-modeling.md)
- [DailyDialog 資料準備與正式標註](../../data/sources/dailydialog/README.md)
- [標註與整合流程](../../data/annotation/README.md)
- [共用序列格式](../../data/sequence-format.md)
