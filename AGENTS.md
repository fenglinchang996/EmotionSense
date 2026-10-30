# EmotionSense 專案指引

本專案建立繁體中文與英文的文本情緒多標籤分類模型與網站（涵蓋短文本、長文本逐句與多輪對話）。

## 開發與目錄約定

- Python 指令一律透過 `uv run` 執行。
- 核心目錄與入口：
  - `docs/`：任務定義與系統規格（見 `docs/target-definition.md`）。
  - `taxonomy/`：情緒分類定義、JSONL 與訓練映射（見[分類定義](taxonomy/taxonomy-fine.md)與[訓練映射](taxonomy/taxonomy-map.md)）。
  - `data/`：語料收集、下載、清洗與各來源的情緒標註決策（見 `data/README.md`；原始資料存於各來源 `raw/`，不提交 Git）。
  - `tasks/`：各任務（如 `tasks/short_text/`）之訓練資料合併、檢查、切分與模型訓練（見 `tasks/short_text/README.md`）。
  - `utils/`：跨任務通用工具（運算裝置偵測、多標籤分類指標計算等）。
- 資料與任務管道原則：
  - **三段式分層管線**：
    1. **語料準備**：各來源依資料特性清洗（`extract.py` 擷取與 `screen` 篩選為軟性建議），硬性要求產出符合規格的 `<task>/prepared.jsonl`。F／G／T 收集範圍為獨立確認資料範圍的做法，存於來源的 `short_text/scope/short-text-scope.<模型或規則>.jsonl`，不進入 prepared 或 tasks。
    2. **標註決策**：標註結果存於各來源 `<task>/annotations.jsonl`。短文本可由 [`data/common/annotation_inspect.py`](data/common/annotation_inspect.py) 即時進行出廠驗收，任務端 `merge.py` 時自動強制全檢。
    3. **任務訓練**：任務端自來源 annotations 一站式驗收合併、切分並訓練模型（`merge -> split -> stats -> train`）。
  - **引入前先評估與討論**：引入新資料集或為任務準備資料時，必須先查閱 `data/text-source-acquisition-plan.md` 評估語料特性與任務適配性，並向使用者確認清洗規則與 `record_id` 方案後才執行。若另做 F／G／T 統計，判定規則、模型及無法判定時的處理也須先確認。
  - **多任務統一入口**：來源根目錄的 `prepare.py` 只依 `--task`（如 `short_text`）轉交給 `<task>/prepare.py`。各任務各自準備資料，輸出至 `<task>/prepared.jsonl`；`raw/` 與 `structured/` 由來源共用。目錄規範見 [`data/README.md`](data/README.md)。

## 文件與溝通原則

預設使用自然、好讀的繁體中文。撰寫或整理文件時遵守以下規則：

- **單一事實來源（不重複記錄）**：每項規則、定義或數字只寫在該主題的主責文件，其他文件以連結引用，不重複抄寫規則、背景或警告。
- **只寫現行狀態**：文件只描述目前採用的設計與操作方式。已淘汰的過渡方案交由 Git 歷史保存，不在一般文件中保留舊版對照。
- **語句直白、少用分號拼接**：直接講重點，多用表格或條列整理結構化資訊；避免為了壓縮字數而用大量分號（`；`）把多件事硬塞進同一長句。
- **不寫防禦性贅語**：有明確數字或來源時直接寫出；除非會導致資料損毀或執行錯誤，否則不要反覆加上「目前僅為規劃、尚未驗證、不保證完全一致、待日後決定」等免責套話。
