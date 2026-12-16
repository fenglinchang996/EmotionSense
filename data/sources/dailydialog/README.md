# DailyDialog

DailyDialog 是英文日常雙人對話語料（見[原始論文](https://aclanthology.org/I17-1099/)），採用 [diixo/daily-dialogs-dataset](https://github.com/diixo/daily-dialogs-dataset) 的固定 commit 鏡像，版本與 SHA-256 見 [source.json](source.json)（對照 [Hugging Face datasets 2.0.0](https://github.com/huggingface/datasets/blob/2.0.0/datasets/daily_dialog/dataset_infos.json)）。

## 下載與解壓

在專案根目錄下載並解開外層與三個切分壓縮檔（使用 macOS `tar` 移除外層目錄）：

```bash
uv run python -m data.common.download dailydialog
tar -xf data/sources/dailydialog/raw/ijcnlp_dailydialog.zip -C data/sources/dailydialog/raw --strip-components 1 --exclude .DS_Store
uv run python -m zipfile -e data/sources/dailydialog/raw/train.zip data/sources/dailydialog/raw
uv run python -m zipfile -e data/sources/dailydialog/raw/validation.zip data/sources/dailydialog/raw
uv run python -m zipfile -e data/sources/dailydialog/raw/test.zip data/sources/dailydialog/raw
```

`raw/` 同時包含全量檔（`dialogues_*.txt`）與作者提供的三個切分目錄（`train/`、`validation/`、`test/`）。管線只讀取三個切分檔，避免與全量檔重複（`topic` 僅存在於全量檔，不納入）。

## 處理流程與規則

在專案根目錄依序執行：

```bash
uv run python -m data.sources.dailydialog.structure
uv run python -m data.sources.dailydialog.extract
uv run python -m data.sources.dailydialog.prepare
```

1. **`structure.py`（`raw/` → `structured/`）**：讀取三個切分的文字、emotion 與 act 檔，輸出 `structured/{train,validation,test}.jsonl`：
   - `source.record_id` 採 `<切分名稱>-<6 位一基行號>`（例如 `train-000022`，保留 `validation` 名稱），`kind` 為 `dialogue`，`source_split` 將 `validation` 對應為 `dev`。
   - 發話以 `__eou__` 切分並去除首尾空白（保留內部空白、標點、拼字與大小寫）。
   - emotion 與 act 依原始代碼轉為來源英文名稱，分別存入 `original_labels`（如 `["happiness"]`、`["no emotion"]`）與額外欄位 `act`；`speaker_id` 先填 `null`。
2. **`extract.py`（`structured/` → `extracted.jsonl`）**：依 `test → validation → train` 順序讀取，透過[共用準備流程](../../README.md#共用語料準備流程)清理並移除重複：
   - 若單筆對話由至少兩句的相同區塊完整重複組成，只保留第一個區塊。
   - 依雙人輪替結構，由第一句起交替填入推導的 `speaker_id`（`"A"`、`"B"`）。
   - 使用 `text_sequence_key` 跨紀錄精確比對並移除重複，保留較早遇到的紀錄及其完整原標籤。
3. **`prepare.py`（`extracted.jsonl` → `prepared.jsonl`）**：呼叫 `run_prepare` 選取並驗證標準欄位（不保留 `act`）。

來源測試：

```bash
uv run python -m unittest data.sources.dailydialog.test_structure
```

## 資料驗收

原始三個切分合計 13,118 段對話（來源 `readme.txt` 記載的 11,318 與實際檔案不符），整理後共保留 12,372 段對話、97,564 則發話：

| 原始切分 | 輸入對話 | 保留對話 | 移除重複 |
| --- | ---: | ---: | ---: |
| test | 1,000 | 996 | 4 |
| validation | 1,000 | 991 | 9 |
| train | 11,118 | 10,385 | 733 |
| 合計 | 13,118 | 12,372 | 746 |

## 正式標註

目前採用 `annotation_runs/fine-2026-11-19-final/`（248 批、每批最多 50 段對話，模型 `gpt-6-sol`、reasoning `medium`），並以 `--llm-only` 整合至 `annotations.jsonl`（其中含 69 則 `unknown`）。本機審閱與比較紀錄保留在該 run 目錄的 `comparison.md` 與 `gemini-review.md`（不提交 Git）。

[label_mapping.json](label_mapping.json) 提供來源標籤對應，供需要純來源模式時使用。下游訓練入口見[長文本任務](../../../tasks/long_text/README.md)。
