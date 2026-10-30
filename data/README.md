# 語料目錄

`data/` 負責文字語料的收集、爬取與清洗，並保存各來源的情緒標註決策。原始資料由來源共用，任務專用程式與產物放在來源的任務子目錄。各任務以 `prepared.jsonl` 保存準備結果、`annotations.jsonl` 保存標註決策。F／G／T 收集範圍統計獨立存於任務的 `scope/`，不進入標註與訓練管線。

## 來源目錄結構與準備規範

每個資料集位於 `data/sources/<dataset>/`，遵循以下標準結構：

```text
data/sources/<dataset>/
├── README.md               # 來源說明、操作方式與授權限制
├── source.json             # 按需提供下載網址與 SHA-256 校驗碼
├── raw/                    # 共用原始檔案（保留原貌，不提交 Git）
├── structured/             # 按需提供完整原文結構（不提交 Git）
├── crawl.py                # 按需提供來源取得工具
├── structure.py            # 按需提供原始格式解析工具
├── prepare.py              # 統一入口，依 --task 轉交任務實作
└── short_text/
    ├── extract.py          # 建議提供，擷取文字與穩定 Id
    ├── prepare.py          # 短文本專用的準備與驗收規則
    ├── candidates.jsonl    # 按需產生中間候選（不提交 Git）
    ├── prepared.jsonl      # 供下游任務讀取的標準語料（不提交 Git）
    ├── annotations.jsonl   # 情緒標註決策歷史
    ├── annotation-pending.jsonl # 按需產生待標註清單（不提交 Git）
    ├── classify_scope.py   # 按需提供獨立 F／G／T 統計工具
    └── scope/              # 按需保存獨立分類結果（不提交 Git）
        └── short-text-scope.<模型或規則>.jsonl
```

只建立來源實際支援的任務目錄。新增長文本流程時，在來源下建立與 `short_text/` 同層的 `long_text/`，由自己的 `prepare.py` 產出 `prepared.jsonl`。原始資料與完整結構不按任務複製。

來源根目錄的 `prepare.py` 只負責選擇任務，不包含清洗或標註規則。執行 `uv run python -m data.sources.<dataset>.prepare --task short_text` 會轉交給 `short_text/prepare.py`，其餘參數原樣傳入。也可直接執行 `uv run python -m data.sources.<dataset>.short_text.prepare`；任務專用參數以此指令加上 `--help` 查看。

### `structured/` 中間結構（選用）

當來源原始檔為非結構化或複合格式（如 PTT 原始 HTML、網頁爬蟲、影視劇本字幕串）時，可建立 `structure.py` 將其解析為保留完整原文結構（如發文者、時間、段落、推文串）的中間 JSON 存入 `structured/`。此目錄具備可重建性，不提交 Git。

### 短文本準備流程

語料準備的內部清洗方式容許各來源因應原始格式彈性實作；`short_text/extract.py` 擷取與中間篩選為軟性建議流程。所有短文本來源對外遵守同一項硬性契約：最終由 `short_text/prepare.py` 驗收並輸出合規的 `short_text/prepared.jsonl`。

標準建議步驟如下（任務工具的指令形式為 `uv run python -m data.sources.<dataset>.short_text.<module>`）：

1. `short_text/extract.py`（建議）：從 `raw/` 或 `structured/` 產生 `short_text/candidates.jsonl`。每筆含 `text`、`source`（`dataset`、`record_id`）；來源有適用的固定切分時，也帶入 `source_split`。
2. 篩選（選用）：若推文或文本需經長度或品質篩選，可在中間執行，並在來源 README 記錄方式與決策檔。
3. `short_text/prepare.py`（必備）：輸出標準 `short_text/prepared.jsonl`，不呼叫模型。

需要獨立確認資料收集範圍（F／G／T）時，由來源獨立產出 `short_text/scope/short-text-scope.<模型或規則>.jsonl`，以穩定 Id 對應分類。每筆的 `scope` 只含 `formats`、`genres`、`topics`，不記模型名稱；模型或規則標在檔名。此檔為獨立評估語料分布之用，不提交 Git，prepared、標註與訓練流程均不讀取它。

以 `uv run python -m data.common.scope_inspect <dataset>` 統計獨立 scope 檔。加上 `--record-id <Id>` 可按 Id 對照 prepared 的原文與 scope；若有多份分類檔，以 `--scope-file <檔案>` 指定。查詢時才讀 prepared，不會寫回資料。

各階段遵守以下契約：

1. **準備結果的文字唯一**：`short_text/prepared.jsonl` 中相同文字只保留一筆，避免重複；`short_text/candidates.jsonl` 可保留重複文字的來源 Id 供回查。
2. **穩定唯一的 `record_id`**：每筆文字分配一個能回查原始資料的字串 Id（例如 `CVAS-0001`）。
3. **過濾無效內容**：剔除空白文字與不可解碼的亂碼。
4. **輸出格式**（UTF-8 JSONL，每行一個 JSON 物件）：

   - **短文本（`short_text/prepared.jsonl`）**：

     ```json
     {
       "text": "這部電影很好看",
       "source": { "dataset": "<dataset>", "record_id": "0001" }
     }
     ```

     `text` 保留原始單位的完整文字（非空白字串），不依參考長度拆句；`source.dataset` 與 `source.record_id` 為回查溯源資訊。

     `source_split` 是可選的頂層欄位。來源已有適用於本任務的固定切分時，`short_text/prepare.py` 須在每筆紀錄填入 `train`、`dev` 或 `test`，並將來源使用的 `validation` 等名稱統一為 `dev`。沒有可用切分時，整個來源都省略此欄位。來源的 `README.md` 記錄是否沿用既有切分及其切分單位。

   - **長文本與對話**：資料契約另行定義，短文本的整筆標註規則不直接套用到逐句或逐發話標註。

可參考 [Chinese EmoBank](sources/chinese_emobank/README.md) 的來源流程。

### 短文本情緒標註決策

標註結果存於 `data/sources/<dataset>/short_text/annotations.jsonl`，使用 UTF-8 JSONL，每行一個 JSON 物件。情緒標註只依 prepared 的整筆 `text` 判斷，`source` 用來對回原文。

```json
{
  "text": "這部電影很好看",
  "source": { "dataset": "example_dataset", "record_id": "0001" },
  "labels": ["approval"],
  "taxonomy_version": "fine",
  "verified": false,
  "evidence": "「很好看」是說話者對電影的肯定評價。",
  "labeler": {
    "kind": "llm",
    "model": "example-model",
    "reasoning": "think=false"
  },
  "recorded_at": "2026-10-30T08:00:00.000001Z",
  "change_reason": "首次標註"
}
```

| 欄位               | 規則                                                                                                                                                                                      |
| ------------------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `text`、`source`   | 保存標註時的原文與來源 Id，用於發現同 Id 的文字修訂。                                                                                                                                     |
| `source_split`     | 不寫入決策檔；合併時從最新 prepared 取得。                                                                                                                                                |
| `labels`           | 非空、無重複的分類 `id` 陣列，依 `taxonomy_version` 定義判斷。`neutral` 與 `unknown` 必須各自單獨使用。                                                                                   |
| `taxonomy_version` | 標註使用的分類識別名稱（如 `"fine"`）。                                                                                                                                                   |
| `verified`         | 依本專案分類標準覆核並認可整組標籤後才設為 `true`。官方人工標籤與 LLM 標註匯入時均為 `false`，標註者是 human 不代表已完成專案覆核。                                                                                                                |
| `evidence`         | LLM 標註時必填（人工標註可選），直接指出各個已選標籤對應的原文片段與原因（或判為 `neutral`／`unknown` 的原因），不寫未選標籤的排除過程。人工改標時須同步修正或移除此欄。                  |
| `labeler`          | 標籤產生者資訊：`kind`（`"llm"` 或 `"human"`）、`model`（模型名稱或 `null`）、`reasoning`（思考設定或 `null`）。人工僅認可 LLM 標籤時仍保留 `llm`；人工自行標註或改標籤時才改為 `human`。 |
| `recorded_at` | 保存工具產生的 UTC 時間，用於選取最新正式決策。舊紀錄可缺少。 |
| `change_reason` | 新增、修訂或確認的原因。舊紀錄可缺少。 |

#### 歷史分組與最新決策

`prepared.jsonl` 決定目前要處理的文字，`annotations.jsonl` 是下游唯一採用的正式決策來源。每行都是完整決策，既有紀錄不覆寫。官方原標籤、生成種子與候選批次不直接進入訓練。

歷史以 **`source.dataset + source.record_id + text`** 分組，文字必須完全一致，不做空白或標點正規化。查找、去重與合併都再限定本次的 `taxonomy_version`。同一 Id 的不同文字各有歷史，文字 A → B → A 時可沿用 A 的決策。不同分類版本不互相沿用，即使 labeler 相同也要重新標註。

同組、同分類版本的最新決策依下列順序選取：

1. 有 `recorded_at` 時，選時間最大的一筆，不依檔案排列。相同時間出現兩筆紀錄會驗證失敗。
2. 整組都沒有時間時，選檔案中最後一筆。新舊混合時，有時間的紀錄優先。

`recorded_at` 由保存工具在鎖內產生 UTC 時間，精度為微秒，且晚於同組上一筆時間。系統時鐘相同或倒退時順延一微秒。批次不必提供時間，傳入的時間也不會被採用。舊紀錄原樣保留，不補猜時間或原因；沒有時間的歷史仍須保留原有順序。

`change_reason` 記錄為何新增或修改決策，與解釋標籤依據的 `evidence` 不同。修訂及人工確認必須透過 `--change-reason` 明確提供本次原因，套用整批；不同原因拆成不同批次。複製既有決策時，其 `change_reason` 不會被當成本次修訂理由。新分組未提供原因時，工具記為「新增標註決策」；來源匯入工具可提供固定、明確的匯入原因。

資料刪除與尚未完成標註的改文不會新增決策事件。來源 Id 已從 prepared 移除時，歷史保留，但不列入待標註或訓練。

#### 標註前選取與保存判斷

**呼叫 LLM 前先決定要不要標註**，比較本次預定的完整 `labeler`（kind、model、reasoning）與同組、同分類版本的最新決策：

| 情況 | 處理 |
| --- | --- |
| 沒有相同文字與分類版本的決策 | 需要標註。 |
| 最新決策已人工確認 | 自動選取略過；修改須走人工確認的修訂流程。 |
| 最新決策的 labeler 相同 | 略過，不呼叫 LLM。 |
| 最新決策的 labeler 不同 | 列入重標。 |
| 相同 labeler，但明確要求重跑 | 使用 `--force`，只重標尚未人工確認的決策。 |

變更提示詞或標註規則而 labeler 未變時，須明確強制重標，並在保存時記錄原因。模型比較結果先留在候選批次，確定採用後才寫入正式 annotations。

**保存結果時再決定要不要新增歷史**，所有來源共用以下規則：

| 情況 | 處理 |
| --- | --- |
| 該文字與分類版本沒有決策 | 新增。 |
| `labels、labeler、verified、evidence` 與最新決策相同 | 略過；labels 順序、recorded_at、change_reason 不算差異。 |
| 與最新決策不同 | 一般匯入整批報衝突；明確 `--revise` 才新增。 |
| 人工確認原答案 | `--confirm` 新增 verified=true 的完整決策，保留原標註者與答案。已確認且內容相同時略過。 |

比較對象是最新決策，不是整份歷史。答案 A → B → A 的最後一次 A 仍是新修訂。已人工確認的同文決策，修訂後也必須經人工確認。程式匯入原標籤不依 labeler 跳過，而是產生確定的結果後走保存比較，避免漏掉來源標籤變化或蓋掉人工修訂。

#### 批次保存與唯讀驗收

批次結果須包含**標註時實際閱讀的原文**，不得只保存 Id 和標籤再補上目前 prepared 文字。每批可只涵蓋部分紀錄，使用上方格式，或由來源匯入工具轉換。

保存工具驗證整批格式、指定分類版本的標籤、互斥規則、目前原文與決策衝突。本批有錯就不寫入；通過後保留既有位元組並追加新決策，以加鎖和原子替換避免留下半批結果。

標準格式使用 [`annotation_decisions.py`](common/annotation_decisions.py)：

```bash
# 一般匯入：新增文字群組，保留已有答案
uv run python -m data.common.annotation_decisions <dataset> batch.jsonl --taxonomy-version fine

# 明確改標：也可包含本次首次標註的紀錄
uv run python -m data.common.annotation_decisions <dataset> batch.jsonl \
  --taxonomy-version fine --revise --change-reason "更換模型重新標註"

# 人工確認：batch.jsonl 保留最新答案與 labeler，只將 verified 改為 true
uv run python -m data.common.annotation_decisions <dataset> batch.jsonl \
  --taxonomy-version fine --confirm --change-reason "人工核對原文與標籤"
```

`--confirm` 要求同組、同分類版本已有決策。工具不執行情緒判斷，也不自動將驗證成功的結果設為 `verified: true`。各來源的批次格式與匯入方式見來源 README。

保存預設使用 `fine` 與 `taxonomy/taxonomy-fine.jsonl`。其他版本在 pending 選取與保存時，都必須同時指定 `--taxonomy-version` 與同一份分類定義 `--taxonomy <JSONL>`，批次每筆也須標明該版本。共用載入器在選取前檢查分類檔存在、標籤 ID 唯一、label_kind 與 exclusive 合法，並驗證該版本的既有決策，通過後才產生工作清單。分類定義沿用 taxonomy JSONL 的 id、label_kind 與 exclusive 格式，不可只更名就假設版本相容。

`uv run python -m data.common.annotation_inspect <dataset>` 進行目前短文本訓練採用的 `fine` 驗收：所有歷史行驗證格式，fine 歷史另驗證標籤與互斥規則，再檢查 prepared 覆蓋及 family／go 映射。其他分類版本不參與 fine 合併，標籤在其保存時依指定分類檔驗證。缺少決策與只有其他文字的 Id 分別列為 missing、changed。加上 `--record-id <Id>` 可查看目前文字群組的最新 fine 決策與修訂次數。

#### 待標註清單

共用 [`annotation_pending.py`](common/annotation_pending.py) 在呼叫 LLM 前選出待處理文字，不呼叫模型，也不保存標籤：

```bash
# 只補標：不考慮模型差異
uv run python -m data.common.annotation_pending <dataset> \
  --taxonomy-version fine \
  --output data/sources/<dataset>/short_text/annotation-pending.jsonl

# 指定這次的模型：補標並挑出需要重標的資料
uv run python -m data.common.annotation_pending <dataset> \
  --taxonomy-version fine --model <model> --reasoning <setting> \
  --output data/sources/<dataset>/short_text/annotation-pending.jsonl
```

不設定 reasoning 時省略 `--reasoning`，表示 null。明確要求相同模型重跑時加 `--force`。程式回報 new、changed、relabel 與各類略過筆數，輸出只含 prepared 文字與來源，不附舊答案。若只處理部分資料，從清單取出本批即可；輸出路徑不得與 prepared 或正式 annotations 相同。

清單可重建，不參與合併，也不手動維護完成狀態。一般補標或換模型重標時，開始、接續及每批保存後，使用同一分類版本與 labeler 參數重新產生。即使清單過期，保存工具仍會核對目前 prepared 與正式決策。三個來源均使用共用入口，資料夾下只保存工作清單，不另設 pending 程式。

`--force` 是本次主動重跑的選取：先固定清單並拆成批次，每批只處理一次。強制重標的執行進度以本次批次管理，不能反覆重建全量強制清單，因為相同答案不會新增決策，正式歷史也不記錄每次模型呼叫。

## 保存原則

- 原始資料存於各來源 `raw/`，保留來源原貌，不提交 Git。可由檔案網址取得的來源以 `source.json` 記錄網址與校驗碼；其他來源依其 README 記錄取得方式。
- 中間候選檔、待標註清單、獨立範圍分類檔與準備結果不提交 Git。情緒標註決策保存在來源任務的 `annotations.jsonl`，一般來源可提交 Git；PTT 的文章與推文語料以及標註決策不提交 Git，須另行備份。其餘未提交的資料需要跨環境保留時也須備份。
- 資料取得狀態與限制以[來源總表](text-source-acquisition-plan.md)為準。

個別來源的檔案安排與操作方法，見其來源目錄下的說明或程式。

## 規劃文件

- [文本收集範圍](text-collection-scope.md)：文本格式、文類、主題與保留切分原則。
- [文本資料來源總表](text-source-acquisition-plan.md)：唯一來源清單、取得狀態、適用任務與限制。
