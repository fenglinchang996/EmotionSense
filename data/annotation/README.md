# 標註與整合

本文件說明共用的 LLM 批次標註與正式標註整合流程。執行前需先準備好 `data/sources/<dataset>/prepared.jsonl`（資料契約見[共用序列格式](../sequence-format.md)），以下指令皆從專案根目錄執行。

## LLM 標註

標註 prompt 傳入各標籤的 `id`、`zh`、`label_kind`、`exclusive`、`definition_zh`，以及[共用標註原則](../../taxonomy/annotation-rules.md)與該批資料結構對應的專屬規則（[文章](../../taxonomy/annotation-rules-article.md)、[對話](../../taxonomy/annotation-rules-dialogue.md)或[短文本](../../taxonomy/annotation-rules-short-text.md)）。`boundary_zh` 留在分類文件中供查閱，不送入 prompt。

### 啟動與續跑

先確認對應 runner 的本機環境已就緒，再建立新的 run（預設參數與完整選項見 `start --help`）：

```bash
# 建立新 run 並開始標註（可加 --max-batches 1 先試跑第一批）
uv run -m data.annotation.annotate start <dataset> <run_name>

# 沿用既有 run 續跑（自動跳過已完成批次並重跑失敗批次）
uv run -m data.annotation.annotate resume <dataset> <run_name>
```

- 同一個 run 一次只開一個程序；需要並行請用 `--workers` 指定併發數。
- 驗收通過的候選存於 `annotation_runs/<run_name>/<batch>/candidate.jsonl`。若該批未產出候選檔，可在同目錄查看 `events.jsonl`、`stderr.log` 與 `response.json` 排查原因。

## 抽查與驗收建議

新來源跑完首批候選（或全量整合前），建議搭配[正式定義](../../taxonomy/taxonomy-fine.md)快速抽查以下項目：

- **輸入與結構對齊**：確認 `prepared.jsonl` 內容無異常、說話者與發話順序正確，且沒有把非說話者的情緒或引用語氣誤歸到說話者身上。
- **整體分布與異常比例**：檢查各標籤數量、`neutral` 與 `unknown` 占比是否合理，特別留意過高或過低的類別。
- **跨版本比較**：比較不同設定或模型產出的候選時，先確認比對的是同一批 `prepared.jsonl` 紀錄，同時觀察增減與重疊比例，並抽讀完整語境與 `llm_evidence`，而不是只看總數變化。
- **常見易混淆處**：留意一般事務詢問誤標為 `curiosity`、禮貌客套誤標為情緒、把外部判斷把握誤標為自身 `confidence`，以及合併類別（如 `jealousy`、`embarrassment`）是否涵蓋完整語義。

## 整合正式標註

已有至少一批候選檔（或只使用來源原標籤）時，產生正式的 `annotations.jsonl`（來源映射、合併規則與驗證細節見[annotations.jsonl 規格](../sequence-format.md#annotationsjsonl)）：

```bash
# 純來源標籤
uv run -m data.annotation.integrate <dataset> --source-only

# LLM 與來源標籤合併
uv run -m data.annotation.integrate <dataset> --run <run_name>

# 只使用 LLM 標籤
uv run -m data.annotation.integrate <dataset> --run <run_name> --llm-only
```

[integrate.py](integrate.py) 會整合該 run 所有已有 `candidate.jsonl` 的批次並替換 `annotations.jsonl`，續跑完成後再重跑一次即可更新。
