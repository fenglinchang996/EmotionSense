# 短文本情緒分類任務 (`tasks/short_text`)

本目錄負責短文本情緒多標籤分類任務，涵蓋資料合併檢查、切分與模型訓練。各來源的標註決策保存在 `data/sources/<dataset>/short_text/annotations.jsonl`。

## 依賴關係

- **語料與決策輸入**：讀取 `data/sources/<dataset>/short_text/prepared.jsonl` 與同來源的 `short_text/annotations.jsonl`。
- **分類定義**：見[Fine 分類定義](../../taxonomy/taxonomy-fine.md)，程式讀取 `taxonomy/taxonomy-fine.jsonl`，透過 `--mapping family`、`go` 或 `go-compact` 選擇訓練映射。
- **訓練資料範圍**：各映射的輸出類別與未映射資料排除規則見[訓練映射](../../taxonomy/taxonomy-map.md#訓練映射)。實際訓練與評估筆數可能少於固定切分檔筆數，可用 `stats.py --mapping` 查看。

## 目錄結構

```text
tasks/short_text/
├── README.md               # 任務說明與操作指令（本檔）
├── common.py               # 任務路徑常數與分類映射載入
├── annotations/             # 從來源 prepared 與標註決策產生的任務資料（受 Git 忽略）
│   ├── short-text.full.jsonl # 合併後的完整標註
│   └── splits/
│       ├── short-text.train.jsonl # 固定的訓練集
│       ├── short-text.dev.jsonl   # 固定的驗證集
│       └── short-text.test.jsonl  # 固定的測試集
├── merge.py                # 一站式驗收並合併各來源標註至 short-text.full.jsonl
├── split.py                # 切分 train / dev / test
├── stats.py                # 統計指定標註檔或切分檔
├── train.py                # 訓練多標籤分類模型
├── evaluate.py             # 評估模型於指定切分之整體與各類別詳細指標
└── predict.py              # 互動與單句推論 CLI
```

## 合併驗收

來源的 prepared 與標註決策格式見[資料目錄規範](../../data/README.md)。合併檔與切分檔保留 prepared 提供的 `source_split`。

`merge.py` 掃描各來源的 `short_text/prepared.jsonl`，以 prepared 的紀錄為準，依來源、Id 與完整原文查找 `fine` 的最新正式決策，選取方式依[決策歷史規範](../../data/README.md#歷史分組與最新決策)。合併保留所選決策已有的 `recorded_at` 與 `change_reason`。來源已移除的 Id 不進入合併檔。合併時由 [`data.common.annotation_inspect`](../../data/common/annotation_inspect.py) 驗證格式、標籤與文字對齊；缺少標註檔、缺少決策或文字變更未處理時，預設停止合併。明確指定 `--skip-unresolved` 才暫時排除這些紀錄。跨來源遇相同文本時，依優先級（人工認可 `verified: true` 優先，同級保留首見）去重保留一筆，確保任務端文本唯一且流程不中斷。

## 常用指令

```bash
# 1. 一站式驗收並合併各來源標註至 annotations/short-text.full.jsonl
uv run python -m tasks.short_text.merge
# 使用者決定暫不納入尚未標註或文字已變動的紀錄時，才加上 --skip-unresolved

# 2. 驗證並產生固定的 train / dev / test 檔案
uv run python -m tasks.short_text.split

# 3. 查看切分的標籤統計與分類映射分布
uv run python -m tasks.short_text.stats \
  short-text.train.jsonl short-text.dev.jsonl short-text.test.jsonl \
  --mapping family

# 也可只查看合併檔
uv run python -m tasks.short_text.stats short-text.full.jsonl --mapping family

# 4. 訓練多標籤分類模型
uv run python -m tasks.short_text.train --mapping family

# 使用精簡映射訓練（沿用固定切分，不需重新 merge 或 split）
uv run python -m tasks.short_text.train --mapping go-compact

# 5. 評估切分指標（支援自訂門檻與類別排序）
uv run python -m tasks.short_text.evaluate --mapping family --split test
uv run python -m tasks.short_text.evaluate --mapping go-compact --split test
uv run python -m tasks.short_text.evaluate --mapping family --split test --threshold 0.35 --sort-by f1

# 6. 單句或互動式情緒預測（可選 --threshold 與 --top-k）
uv run python -m tasks.short_text.predict --text "這部電影很好看！" --mapping family
uv run python -m tasks.short_text.predict --text "這部電影很好看！" --threshold 0.6 --top-k 3
uv run python -m tasks.short_text.predict --mapping family  # 互動模式
```

`stats.py` 接受 `annotations/` 或 `annotations/splits/` 內的檔名，不需輸入路徑。輸入兩個以上檔案時，各檔筆數占比以所有輸入檔案的筆數總和為分母。一般 label 占比以各檔總筆數為分母；映射後的 label 占比以可映射筆數為分母。多標籤資料的各項占比可合計超過 100%。

`split.py` 優先沿用 `source_split`。來源只有 train/test 時，若原 train 至少有兩筆，便依固定雜湊順序取約一成作 dev，原 test 保持不變。沒有 `source_split` 的來源則依來源 ID 固定切為 8:1:1。`source_split` 記錄來源原切分，最後的資料集切分由輸出檔名表示。自動分出的 dev 以單筆紀錄為單位；同作者、作品或討論串的來源須先依[切分互斥原則](../../data/text-collection-scope.md#原文保留與切分原則)確認適用性。

`train.py` 只讀三個切分檔，不會重新切分。來源標註變動後，依序重跑 `merge.py`、`split.py`、`train.py`。訓練時在驗證集（dev）監控 loss，實作 Early Stopping（預設 `--patience 12`）並自動回滾保存 dev loss 最低之最佳權重 checkpoint。訓練產物包含各切分的特徵向量快取（`artifacts/short_text_<mapping>_<split>_vectors.pt`）與分類器權重（`artifacts/short_text_<mapping>_classifier.pt`）。訓練時比較檔案修改時間：哪個切分檔變動就重算哪個向量；訓練集變動則重訓分類器；映射變動則全部重算並重訓。`--force` 會重算全部向量並重訓。

`predict.py` 預設判定門檻為 `--threshold 0.5`，並列出機率最高的前 `--top-k 5` 個情緒家族。高於門檻的標籤會在輸出前標記星號（★）。
