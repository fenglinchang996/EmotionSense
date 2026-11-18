# 長文本與多輪對話情緒辨識

以完整文章或對話為上下文，逐發言輸出多標籤結果。目前使用 DailyDialog。

## 資料流程

`來源 annotations → merge → long-text.full.jsonl → split → train／dev／test`

`merge.py` 讀取 `data/sources/dailydialog/annotations.jsonl`，訓練答案使用 `units[].labels`。保留完整對話、發言順序與中繼資料，不按單句去重。`split.py` 依 `source_split` 切分，不重新抽樣。

產物位於 `tasks/long_text/annotations/`：

```text
annotations/
├── long-text.full.jsonl
└── splits/
    ├── long-text.train.jsonl
    ├── long-text.dev.jsonl
    └── long-text.test.jsonl
```

來源標註更新後，在專案根目錄依序執行：

```bash
uv run python -m tasks.long_text.merge
uv run python -m tasks.long_text.split
```

## 模型與評估

[config.toml](config.toml) 管理 mapping、模型、訓練與評估設定。每則發言先取得句向量，再依對話順序經位置編碼與 Transformer 分類；目前不加入說話者編碼。

訓練與評估逐發言套用[分類對應](../../taxonomy/taxonomy-map.md)，先移除 `unmapped_sources` 標籤，再對應剩餘標籤。沒有剩餘標籤的發言不參與 loss 與評估，文字仍保留作為上下文。全零 target 僅作為無答案的占位值，不視為所有類別皆為負例。原始標註、合併檔與切分檔保留完整 fine 標籤。

```bash
uv run python -m tasks.long_text.train
uv run python -m tasks.long_text.evaluate
uv run python -m tasks.long_text.predict
```

訓練按 dev loss 保存最佳 epoch。`taxonomy.mapping` 與 `train.use_pos_weight` 決定模型檔名：目前未加權 go-compact 使用 `artifacts/long_text_go_compact.pt`；啟用加權會改選 `_weighted.pt`。相同設定重新訓練會覆寫同名模型，保留基準前須先處理輸出版本。選定模型不存在時不改讀其他模型。

向量快取位於 `artifacts/long_text_{train,dev,test}_vectors.pt`，以文本內容、順序、序列邊界與編碼器設定檢查有效性。train 準備 train／dev 向量，evaluate 準備 `evaluate.split` 選擇的切分向量。快取有效時直接讀取，缺少或 metadata 不符時重新計算並覆寫同一檔案。評估使用 checkpoint 的 embedding 設定。

Checkpoint 的 `mapping` 保存訓練時的完整分類對應與輸出標籤順序，`data_metadata.split_sha256` 保存 train／dev 切分檔案的指紋。評估會核對完整分類對應，切分指紋只供追溯。推論從 checkpoint 的 `mapping` 取得標籤順序。標註 run 資訊保留在 annotations。

`evaluate.split` 選擇 dev 或 test。互動預測與評估共用 `evaluate.threshold`；predict 每行接受一則發言。

## 相關文件

- [說話者資訊的模型設計參考](speaker-modeling.md)
- [DailyDialog 資料準備與正式標註](../../data/sources/dailydialog/README.md)
- [標註與整合流程](../../data/annotation/README.md)
- [共用序列格式](../../data/sequence-format.md)
