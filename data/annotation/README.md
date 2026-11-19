# 標註與整合

本文件負責共用標註與整合流程（涵蓋短文本、長文本與對話）。來源取得與清洗見各來源 README；輸入與輸出契約見[共用序列格式](../sequence-format.md)。

先由來源的準備流程產出 `data/sources/<dataset>/prepared.jsonl`。下方指令的 `<dataset>` 是來源目錄名稱，例如 `goemotions` 或 `dailydialog`；所有指令都在專案根目錄執行。

需要 LLM 標註時，先建立 run 並完成至少一批，再整合正式標註。只使用來源標籤時，可直接執行[純來源整合](#整合正式標註)。

## LLM 標註

標註提示使用各標籤的核心定義（`definition_zh`）與[共用標註原則](../../taxonomy/annotation-rules.md)，並保留 `id`、`zh`、`label_kind` 與 `exclusive` 等識別及互斥資訊。`boundary_zh` 不傳入提示，留在分類文件中供檢視案例時參考。每個 run 的 `taxonomy.json` 仍保存完整分類，實際送給 LLM 的內容以各批次的 `prompt.txt` 為準。

先確認本機可以使用已登入的 `codex` CLI，並將 `<run_name>` 換成新的 run 名稱。在專案根目錄執行：

```bash
uv run -m data.annotation.annotate start <dataset> <run_name>
```

`start` 保存本次設定、taxonomy、標註原則與輸入，依 prepared 順序分批並執行標註。預設每批 20 筆完整 record，模型為 `gpt-6-sol`、reasoning 為 `medium`、taxonomy 為 `fine`。批次大小、模型、reasoning 和 taxonomy 在建立 run 時選定，例如加上 `--batch-size 50` 改為每批 50 筆；完整參數見 `start --help`。

執行中斷或分次處理時，沿用同一個 run 續跑：

```bash
uv run -m data.annotation.annotate resume <dataset> <run_name>
```

`resume` 沿用該 run 保存的設定、輸入與 prompt，跳過已有 `candidate.jsonl` 的批次。失敗的批次由下次續跑重新執行。同一 run 一次只啟動一個程序；需要平行處理時，使用 `--workers` 指定同時執行的批次數，預設為 1。`start` 與 `resume` 都可加上 `--max-batches` 限制本次新執行的批數，省略時處理全部剩餘批次。

若想先檢查一批結果，可用以下範例建立 run，只執行第一批：

```bash
uv run -m data.annotation.annotate start <dataset> smoke-20 --max-batches 1
```

完成的候選存於來源目錄下的 `annotation_runs/<run_name>/<batch>/candidate.jsonl`。上述範例的第一批位於 `smoke-20/batch_0001/`。每行是一筆完整 record，可抽看 `units` 內的 `llm_labels` 和 `llm_evidence`；其餘欄位見[序列格式](../sequence-format.md#llm-候選標註)。若沒有候選檔，可在同一批目錄查看 `events.jsonl`、`stderr.log` 與 CLI 已產生的 `response.json`。

確認結果後，使用 `resume <dataset> smoke-20` 繼續該 run；若仍想每次只跑一批，可加上 `--max-batches 1`。

`annotate` 到 LLM 候選為止，不讀取來源標籤映射。已有批次完成後，可依下一節將選定 run 整合為 `annotations.jsonl`。

## 整合正式標註

在專案根目錄選擇一種模式執行：

```bash
# 純來源：預設使用 fine，也可透過 --taxonomy-version 選擇其他分類
uv run -m data.annotation.integrate <dataset> --source-only

# LLM 與來源合併：使用指定 run 的已完成批次
uv run -m data.annotation.integrate <dataset> --run <run_name>

# 只使用 LLM 標籤
uv run -m data.annotation.integrate <dataset> --run <run_name> --llm-only
```

以上方式由 [integrate.py](integrate.py) 寫入來源的 `annotations.jsonl`，替換既有正式標註。LLM 模式整合已有候選檔的批次，至少需要一批；尚未完成的批次會跳過。再次執行會以當時所有已完成批次覆寫同一份檔案。LLM 模式可加上 `--taxonomy-version` 核對 run 的版本名稱。來源 mapping、標籤合併、分類相容性與輸出驗收規則集中於[序列格式](../sequence-format.md#annotationsjsonl)。
