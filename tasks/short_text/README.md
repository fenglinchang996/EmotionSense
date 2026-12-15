# 短文本情緒辨識任務

本目錄負責短文本的多標籤情緒分類，所有步驟共用 [config.toml](config.toml)。

## 資料流

`來源 annotations → merge → short-text.full.jsonl → split → train／dev／test`

輸入來源由 [config.toml](config.toml) 的 `[data].datasets` 指定，合併與切分規則見[任務資料處理](../README.md)，產物寫入 `tasks/short_text/annotations/`（不提交 Git）。

合併檔與切分檔保留完整 `fine` 標籤。訓練與評估套用[分類對應](../../taxonomy/taxonomy-map.md)時，只保留對應後仍有目標標籤的資料，沒有剩餘標籤的樣本會略過。

## 操作方式

在專案根目錄執行：

```bash
uv run python -m tasks.short_text.merge
uv run python -m tasks.short_text.split
uv run python -m tasks.short_text.train
uv run python -m tasks.short_text.evaluate
uv run python -m tasks.short_text.predict
```

- 來源標註或 `datasets` 更新後，重跑 `merge` 與 `split` 即可。
- 模型檔與向量快取存於 `artifacts/`，檔名規則依 `config.toml` 決定（見 [common.py](common.py)）。向量快取以切分文本雜湊與編碼器設定檢查有效性，切換分類對應時可直接重用。

## 相關文件

- [共用序列格式](../../data/sequence-format.md)
- [標註與整合流程](../../data/annotation/README.md)
- [GoEmotions 來源說明](../../data/sources/goemotions/README.md)
- [訓練分類對應](../../taxonomy/taxonomy-map.md)
