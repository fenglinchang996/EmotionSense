# 長文本與多輪對話情緒辨識

以完整文章或對話為上下文，逐句或逐發言輸出多標籤結果。

流程共用同一組指令，以 `article`／`dialogue` 選擇設定、資料與產物目錄。[config.toml](config.toml) 目前配置 `dialogue`；使用文章模式前，在同一檔案加入 `[article]` 及其各項設定。

## 資料流程

`來源 annotations → merge → long-text.full.jsonl → split → train／dev／test`

輸入由所選模式的 `data.datasets` 指定，例如 `[dialogue.data]` 下的 `datasets`。訓練答案使用 `units[].labels`。合併、去重與切分規則見[任務資料處理](../README.md)。

產物位於 `tasks/long_text/annotations/<mode>/`，其中 `<mode>` 為 `article` 或 `dialogue`：

```text
annotations/<mode>/
├── long-text.full.jsonl
└── splits/
    ├── long-text.train.jsonl
    ├── long-text.dev.jsonl
    └── long-text.test.jsonl
```

來源標註或 `config.toml` 的 `datasets` 更新後，在專案根目錄依序執行：

```bash
uv run python -m tasks.long_text.merge dialogue
uv run python -m tasks.long_text.split dialogue
```

## 模型與評估

[config.toml](config.toml) 依模式管理 mapping、模型、訓練、評估與推論設定。每個 unit 先取得句向量，再依序經位置編碼與 Transformer 分類。各模式的 `model_type` 選擇要訓練的模型，兩種模型共用資料處理、訓練、評估與預測流程：

| `model_type` | 說話者資訊 |
| --- | --- |
| `baseline` | 不使用說話者資訊。 |
| `speaker_bias` | 每層、每個 attention head 各自學習「同說話者其他句子」與「不同說話者句子」的偏置，當前句本身的偏置固定為 `0`。設計原理見[可訓練關係偏置](speaker-modeling.md#3-t5-式可訓練關係偏置)。 |

兩種模型都使用 `LayerNorm(語意向量) + position_scale × sin/cos 位置向量`。位置係數是單一可訓練純量，所有位置與維度共用。`model.position_scale` 設定訓練初始值；訓練後的值隨模型權重保存，載入時使用已學到的值。位置係數調整輸入向量，說話者偏置調整 attention 分數，兩者數值不代表同一尺度的影響力。

對話的每個 unit 必須提供非空值的 `speaker_id`，遇到 `null` 就報錯。文章與單句要求 `speaker_id` 為 `null`，在模型內轉成全 `0` 的說話者編號。對話 ID 依每筆 record 內首次出現的順序轉成整數，tensor 在 Dataset、訓練迴圈與模型之間以 `speakers` 傳遞。

訓練與評估逐發言套用[分類對應](../../taxonomy/taxonomy-map.md)，只對應方案納入的來源標籤。沒有剩餘標籤的發言不參與 loss 與評估，文字仍保留作為上下文。全零 target 僅作為無答案的占位值，不視為所有類別皆為負例。原始標註、合併檔與切分檔保留完整 fine 標籤。

```bash
uv run python -m tasks.long_text.train dialogue
uv run python -m tasks.long_text.evaluate dialogue
uv run python -m tasks.long_text.predict dialogue
```

## 模型保存與選用

每次訓練在 `artifacts/long_text/<mode>/models/` 建立獨立目錄，目錄名稱使用包含微秒的時間戳。訓練按 dev loss 更新該目錄內的最佳 checkpoint，每輪完成後更新 loss 紀錄。

```text
artifacts/long_text/<mode>/models/<model_id>/
├── checkpoint.pt
├── metadata.json
├── history.json
└── evaluation.json
```

| 檔案 | 內容與更新方式 |
| --- | --- |
| `checkpoint.pt` | 最佳輪次的權重、模型與訓練相關設定、分類對應、資料 metadata、epoch 與 dev loss。 |
| `metadata.json` | 與最佳 checkpoint 同步更新，保存其中除權重外的全部資訊，以縮排與中文原文呈現，方便直接閱讀與比較設定。 |
| `history.json` | 每輪的 `epoch`、`train_loss`、`dev_loss`，包含未改善的輪次。 |
| `evaluation.json` | 執行 evaluate 後產生，保存當次評估設定、權重 SHA-256、評估資料指紋及完整指標。每次評估覆寫同一檔案。 |

評估與推論在所選模式的設定中各自指定 checkpoint，路徑以專案根目錄為基準。下表欄位皆相對於該模式，例如 `dialogue.evaluate.checkpoint`：

| 設定 | 用途 |
| --- | --- |
| `evaluate.checkpoint` | 要評估的權重。`evaluate.split` 選擇資料切分，`evaluate.threshold` 決定分類門檻。 |
| `predict.checkpoint` | CLI 與網站的 Predictor 載入的權重。`predict.threshold` 決定 CLI 顯示標籤的門檻。 |

兩者從選定 checkpoint 的 `model_type` 與 `model_config` 還原模型。評估時將 `evaluate.checkpoint` 指向要比較的原始模型目錄，評估結果保存在該目錄。

`predict.checkpoint` 固定指向 `artifacts/long_text/<mode>/final/checkpoint.pt`。決定最終模型後，將該模型的 `checkpoint.pt` 與 `metadata.json` 複製到 `final/`，保留原始模型目錄。訓練不會自動更新 `final/`。以下以對話模型為例，將 `<model_id>` 換成選定的模型目錄名稱；文章模型則將 `dialogue` 換成 `article`：

```bash
mkdir -p artifacts/long_text/dialogue/final
cp artifacts/long_text/dialogue/models/<model_id>/{checkpoint.pt,metadata.json} artifacts/long_text/dialogue/final/
```

Dockerfile 從對話模型的固定 `final/` 路徑打包權重，更新模型後不需再改路徑。CLI 載入時會讀取新檔案，已啟動的 API 需重新啟動，容器部署則需重新建置映像檔並部署。

Checkpoint 的 `mapping` 保存訓練時的完整分類對應與輸出標籤順序，`data_metadata.datasets` 保存設定中的資料集名稱，`data_metadata.split_sha256` 保存 train／dev 切分檔案的指紋。評估會核對完整分類對應，並另行記錄當次評估資料的指紋。資料切分維持共用，不複製到各模型目錄。比較已保存的評估結果時，應確認資料指紋、分類對應與門檻一致；資料更新後，可用目前資料重新評估候選模型。

## 向量快取與推論輸入

向量快取位於 `artifacts/long_text/<mode>/vectors/long_text_{train,dev,test}_vectors.pt`，以文本內容、順序、序列邊界與編碼器設定檢查有效性。train 準備 train／dev 向量，evaluate 準備 `evaluate.split` 選擇的切分向量。快取有效時直接讀取，缺少或 metadata 不符時重新計算並覆寫同一檔案。評估使用 checkpoint 的 embedding 設定。

推論從 checkpoint 的 `mapping` 取得標籤順序。predict 每個非空行是一個 unit，未提供說話者時視為單一敘述者。程式呼叫可透過 `predictor.predict(text, speaker_ids=["A", "B", "A"])` 提供對話 ID，數量須與非空行一致，且不能含 `None`。空白文本直接回傳空結果。互動 CLI 與網站目前使用純文字介面。

程式建立 Predictor 時傳入所選模式的設定，例如 `Predictor(load_config("dialogue"))`。網站 API 在啟動時選用 `dialogue` 設定。

## 相關文件

- [說話者資訊的模型設計參考](speaker-modeling.md)
- [DailyDialog 資料準備與正式標註](../../data/sources/dailydialog/README.md)
- [標註與整合流程](../../data/annotation/README.md)
- [共用序列格式](../../data/sequence-format.md)
