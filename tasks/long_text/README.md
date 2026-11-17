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

`common.py` 在內容相同時不重寫檔案。目前模型使用訓練時的切分快照，與正式標註的內容一致，僅 `run_id` 名稱不同。

## 模型與評估

[config.toml](config.toml) 管理 mapping、模型、訓練與評估設定。每則發言先取得句向量，再依對話順序經位置編碼與 Transformer 分類；目前不加入說話者編碼。

訓練與評估逐發言套用[分類對應及資料排除規則](../../taxonomy/taxonomy-map.md#資料排除規則)，保留完整對話作為上下文。

```bash
uv run python -m tasks.long_text.train
uv run python -m tasks.long_text.evaluate
uv run python -m tasks.long_text.predict
```

訓練按 dev loss 保存最佳 epoch。`taxonomy.mapping` 與 `train.use_pos_weight` 決定模型檔名：目前未加權 go-compact 使用 `artifacts/long_text_go_compact.pt`；啟用加權會改選 `_weighted.pt`。相同設定重新訓練會覆寫同名模型，保留基準前須先處理輸出版本。選定模型不存在時不改讀其他模型。

向量快取位於 `artifacts/long_text_{train,dev,test}_vectors.pt`。訓練會核對切分修改時間與 encoder metadata，不符時重建；評估只讀取相符快取。

Checkpoint 保存模型、訓練設定、標籤順序，以及 `data_metadata` 中的三份切分 SHA-256 與完整 mapping 快照。評估依 checkpoint 的 mapping 名稱與版本載入對應檔，因此重現時也須確認對應內容一致。標註 run 資訊保留在 annotations。

`evaluate.split` 選擇 dev 或 test。互動預測與評估共用 `evaluate.threshold`；predict 每行接受一則發言。

## 相關文件

- [說話者資訊的模型設計參考](speaker-modeling.md)
- [DailyDialog 資料準備與正式標註](../../data/sources/dailydialog/README.md)
- [標註與整合流程](../../data/annotation/README.md)
- [共用序列格式](../../data/sequence-format.md)
