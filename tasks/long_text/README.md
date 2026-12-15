# 長文本情緒辨識（文章與對話）

以完整文章或對話為上下文，逐句或逐發話輸出多標籤情緒預測。文章（`article`）與對話（`dialogue`）共用同一組模組指令，透過位置參數 `<mode>` 選擇 [config.toml](config.toml) 中對應的區塊、資料與產物目錄。

## 資料流程

`來源 annotations → merge → long-text.full.jsonl → split → train／dev／test`

輸入來源由 `<mode>.data.datasets` 指定，合併、去重與切分規則見[任務資料處理](../README.md)，產物寫入 `tasks/long_text/annotations/<mode>/`（不提交 Git）。訓練階段另可透過 `<mode>.data.sample_rates` 依來源調整 `train`／`dev` 的抽樣比例。

在專案根目錄執行（文章模式將 `dialogue` 換成 `article`）：

```bash
uv run python -m tasks.long_text.merge dialogue
uv run python -m tasks.long_text.split dialogue
```

## 模型與評估

每個 unit 取得嵌入向量後送入 Transformer Encoder 與分類頭，由 `model_type` 切換架構（詳細位置編碼與超參數見 [config.toml](config.toml)）：

- **`baseline`**（`article`）：標準序列分類器，不使用說話者資訊。
- **`speaker_bias`**（`dialogue`）：在每層、每個 attention head 額外學習同／不同說話者的關係偏置（設計見[說話者資訊的模型設計參考](speaker-modeling.md#3-t5-式可訓練關係偏置)）。
- **說話者輸入**：`dialogue` 每個 unit 必須有非空 `speaker_id`（於每筆 record 內依首次出現順序編號）；`article` 與 `short_text` 固定為 `null`。
- **未對應標籤**：合併與切分檔保留完整 `fine` 標籤。套用[分類對應](../../taxonomy/taxonomy-map.md)後無剩餘目標標籤的 unit 會由 `target_mask` 排除在 loss 與指標外，但其向量仍保留作為前後文上下文。

```bash
uv run python -m tasks.long_text.train dialogue
uv run python -m tasks.long_text.evaluate dialogue
uv run python -m tasks.long_text.predict dialogue
```

## 模型保存與選用

每次訓練會在 `artifacts/long_text/<mode>/models/<timestamp>/` 產出 `checkpoint.pt`、`metadata.json` 與 `history.json`，按最佳 dev loss 更新權重；執行 `evaluate` 會將結果寫回同一模型目錄（設定完全相同時覆寫，變更設定時另存新檔）。各模式評估與推論參數見 [config.toml](config.toml) 的 `[<mode>.evaluate]` 與 `[<mode>.predict]`。

訓練不會自動覆蓋正式部署權重。選定模型後，手動複製到 `artifacts/long_text/<mode>/final/`：

```bash
mkdir -p artifacts/long_text/dialogue/final
cp artifacts/long_text/dialogue/models/<model_id>/{checkpoint.pt,metadata.json} artifacts/long_text/dialogue/final/
```

[Dockerfile](../../Dockerfile) 會將短文本模型與兩個模式的 `final/checkpoint.pt` 打包進映像檔。替換權重後，本機 API 重啟即可生效，容器部署需重新建置映像檔。

## 向量快取與推論介面

- **向量快取**：存於 `artifacts/long_text/<mode>/vectors/`，以文本內容、順序、序列邊界與編碼器設定檢查有效性，過期時自動重建。
- **推論介面**：互動 CLI（`tasks.long_text.predict`）與網站後端（[api/main.py](../../api/main.py)）皆透過 [predict.py](predict.py) 的 `Predictor` 載入模型並推論。

## 相關文件

- [說話者資訊的模型設計參考](speaker-modeling.md)
- [共用序列格式](../../data/sequence-format.md)
- [標註與整合流程](../../data/annotation/README.md)
- 來源說明：[DailyDialog](../../data/sources/dailydialog/README.md)、[EmoryNLP](../../data/sources/emorynlp/README.md)、[Blog-1K](../../data/sources/blog1k/README.md)、[GoEmotions](../../data/sources/goemotions/README.md)
