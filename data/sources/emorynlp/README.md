# EmoryNLP

EmoryNLP 收錄英文影集《六人行》（*Friends*）的場景對話與逐發話情緒標註。下載網址與 SHA-256 見 [source.json](source.json)，標註與整合方式見[標註與整合流程](../../annotation/README.md)。

## 取得與處理流程

在專案根目錄依序執行下載與語料準備：

```bash
uv run python -m data.common.download emorynlp
uv run python -m data.sources.emorynlp.structure
uv run python -m data.sources.emorynlp.extract
uv run python -m data.sources.emorynlp.prepare
```

1. **`structure.py`（`raw/` → `structured/`）**：讀取 `emotion-detection-{trn,dev,tst}.json`（共 897 個場景），攤平為場景級紀錄並保留 `season_id`、`episode_id` 與原始 `utterances`，輸出 `structured/{train,dev,test}.jsonl`（`trn` 對應 `train`，`tst` 對應 `test`）。
2. **`extract.py`（`structured/` → `extracted.jsonl`）**：依 `test → dev → train` 順序讀取，透過[共用準備流程](../../README.md#共用語料準備流程)清理並以 `(speaker_id, text)` 序列移除重複，輸出 782 個場景：
   - 排除包含多人同時發話（`len(speakers) > 1`）或 `#ALL#` 的整個場景。
   - `source.record_id` 使用原始 `scene_id`，`kind` 為 `dialogue`，`units[].speaker_id` 取唯一的 `speakers[0]`，`units[].original_labels` 保留原始 `emotion`，另保留 `utterance_id` 供回查。
3. **`prepare.py`（`extracted.jsonl` → `prepared.jsonl`）**：呼叫 `run_prepare` 選取並驗證標準欄位。

來源測試：

```bash
uv run python -m unittest data.sources.emorynlp.test_structure data.sources.emorynlp.test_extract
```

## 正式標註

目前以 `annotation_runs/fine-2026-11-25/`（模型 `gpt-6.2-sol`、reasoning `medium`、每批 10 場）完成全部 782 場 LLM 標註，並以 `--llm-only` 整合至 `annotations.jsonl`。

## 已知資料限制（重新清理與標註前注意事項）

現行 `extract.py` 只排除了 `len(speakers) > 1` 與 `#ALL#`，以下三類 speaker 問題仍留在 `prepared.jsonl` 中，合計影響 17 個場景；未來重新清理資料或重跑標註時應優先評估處理策略（程式修正或整場排除）：

- **單句文字混入他人台詞（2 句／2 場）**：原始 `speakers` 只列一人，但 `transcript` 內含另一位角色的台詞標記，例如 `s01_e09_c03_u003`（`Ross Geller` 句尾混入 `Susan: Come in.`）與 `s02_e15_c01_u008`（`Joey Tribbiani` 句尾混入 `chandler: ...`）。
- **集體 speaker 名稱（21 句／15 場，與上一項在 `s02_e15_c01` 重疊）**：`Both`、`Guys`、`The Guys`、`The Whole Party`、`Phoebe's Friends`、`Her Friends`、`Joey's Sisters`、`Quartet` 等名稱在原資料中只佔單一陣列元素而未被排除。其中多為眾人齊聲反應或合唱歌詞（例如 `Quartet` 在 `s03_e12_c07`、`s03_e12_c16` 演唱歌詞，且與個別聲部 `The Bass Barber` 並存），容易與同場景個別角色混淆，也涉及歌詞內容與演唱者感受的區分。
- **同角色更換名稱（至少 1 場）**：例如 `s03_e20_c04` 中同一角色在 `u007` 標為 `Woman`，自我介紹後自 `u009` 起改標為 `Lauren`，現行流程會視為兩位不同說話者。
