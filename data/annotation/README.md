# 標註與整合

本文件說明共用的 LLM 批次標註與正式標註整合流程（適用於短文本、長文本與對話）。各來源的準備方式見來源 README，資料契約見[共用序列格式](../sequence-format.md)。

執行前需先準備好 `data/sources/<dataset>/prepared.jsonl`。以下指令皆從專案根目錄執行，`<dataset>` 為來源目錄名稱（例如 `goemotions`、`dailydialog`、`blog1k`）。

## LLM 標註

標註 prompt 傳入各標籤的核心定義（`definition_zh`）、識別與互斥資訊（`id`、`zh`、`label_kind`、`exclusive`），以及[共用標註原則](../../taxonomy/annotation-rules.md)與該批資料結構對應的專屬規則（[文章](../../taxonomy/annotation-rules-article.md)、[對話](../../taxonomy/annotation-rules-dialogue.md)或[短文本](../../taxonomy/annotation-rules-short-text.md)）。`boundary_zh` 留在分類文件中供查閱，不送入 prompt。

建立 run 時會將完整的 `taxonomy.json` 與四份規則檔快照到 run 目錄，實際送給模型的完整提示存於各批次的 `prompt.txt`。

### 啟動與續跑

先確認本機 `codex` CLI 已登入，接著建立新的 run 並開始標註：

```bash
uv run -m data.annotation.annotate start <dataset> <run_name>
```

預設設定為每批 20 筆完整 record、runner `codex`、模型 `gpt-6.2-sol`、reasoning `medium`、taxonomy `fine`。這些選項皆可在建立 run 時以參數覆寫（例如 `--batch-size 50`，完整參數見 `start --help`）。

若想先試跑第一批確認結果，可加上 `--max-batches 1`：

```bash
uv run -m data.annotation.annotate start <dataset> smoke-20 --max-batches 1
```

中斷或分次執行時，沿用同一個 run 續跑即可：

```bash
uv run -m data.annotation.annotate resume <dataset> <run_name>
```

`resume` 會沿用該 run 保存的設定、輸入與 prompt，自動跳過已有 `candidate.jsonl` 的批次並重跑失敗的批次。同一個 run 一次只開一個程序；需要並行時請用 `--workers` 指定併發數（預設為 1），也同樣支援 `--max-batches` 限制本次新跑的批數。

驗收通過的候選存於 `annotation_runs/<run_name>/<batch>/candidate.jsonl`（欄位規格見[LLM 候選標註](../sequence-format.md#llm-候選標註)）。若該批尚未產生候選檔，可在同目錄檢視 `events.jsonl`、`stderr.log` 與 `response.json` 排查原因。

## 抽查與驗收建議

新來源跑完首批候選（或全量整合前），建議搭配[正式定義](../../taxonomy/taxonomy-fine.md)快速抽查以下項目：

- **輸入與結構對齊**：確認 `prepared.jsonl` 內容無異常、說話者與發話順序正確，且沒有把非說話者的情緒或引用語氣誤歸到說話者身上。
- **整體分布與異常比例**：檢查各標籤數量、`neutral` 與 `unknown` 占比是否合理，特別留意過高或過低的類別。
- **跨版本比較**：比較不同設定或模型產出的候選時，先確認比對的是同一批 `prepared.jsonl` 紀錄，同時觀察增減與重疊比例，並抽讀完整語境與 `llm_evidence`，而不是只看總數變化。
- **常見易混淆處**：留意一般事務詢問誤標為 `curiosity`、禮貌客套誤標為情緒、把外部判斷把握誤標為自身 `confidence`，以及合併類別（如 `jealousy`、`embarrassment`）是否涵蓋完整語義。

## 整合正式標註

已有至少一批候選檔（或只使用來源原標籤）時，選擇對應模式產生正式的 `annotations.jsonl`：

```bash
# 純來源標籤（預設使用 fine，可用 --taxonomy-version 指定版本）
uv run -m data.annotation.integrate <dataset> --source-only

# LLM 與來源標籤合併
uv run -m data.annotation.integrate <dataset> --run <run_name>

# 只使用 LLM 標籤（不混入來源原標籤）
uv run -m data.annotation.integrate <dataset> --run <run_name> --llm-only
```

[integrate.py](integrate.py) 會整合該 run 所有已有 `candidate.jsonl` 的批次並替換來源目錄下的 `annotations.jsonl`（未完成的批次會先略過，之後續跑完再重跑一次整合即可更新）。來源映射、合併規則與驗證細節見[annotations.jsonl 規格](../sequence-format.md#annotationsjsonl)。
