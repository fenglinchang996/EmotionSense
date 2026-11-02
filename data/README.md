# 語料與標註處理

`data/` 負責取得語料、準備任務資料與保存標註決策。`prepared.jsonl` 是目前文本的依據。短文本以 `annotations.jsonl` 保存決策歷史；長文本以 `annotations_candidate/` 保存完整候選批次，再與 prepared 整合成 `annotations.jsonl` 交給任務端。

## 文件分工

| 查詢內容                                    | 主責文件                                      |
| ------------------------------------------- | --------------------------------------------- |
| 處理流程、來源目錄、共通標註欄位與保存操作  | 本文件                                        |
| 短文本 prepared／annotations 格式與文字對齊 | [短文本資料格式](short-text-format.md)        |
| 文章、對話與單一短文本序列的格式及快照沿用  | [共用序列資料格式](sequence-format.md)        |
| 情緒分類定義與判讀原則                      | [Fine 分類定義](../taxonomy/taxonomy-fine.md) |
| 語料範圍、F／G／T 與切分原則                | [文本收集範圍](text-collection-scope.md)      |
| 來源清單、取得狀態與適用任務                | [來源總表](text-source-acquisition-plan.md)   |
| 個別來源的取得方式、清洗、ID 與指令         | 各來源的 README                               |
| 合併驗收、切分、統計與訓練                  | [短文本任務](../tasks/short_text/README.md)   |

## 處理流程

1. **評估來源**：查閱來源總表、官方說明與來源 README，檢查語言、上下文完整性、原標籤和使用限制。先確認清洗規則與 `record_id` 方案，再準備資料。
2. **準備語料**：依來源 README 取得原始資料、清洗並輸出任務的 `prepared.jsonl`。原標籤保留供回查，不直接當作專案答案。
3. **選取與標註**：決定分類版本、標註者與範圍，產生待標註清單，依分類定義分批標註。
4. **保存與驗收**：短文本依下方決策保存操作執行。長文本每批保存完整 record 候選，再指定分類版本與標註者整合，規則見[序列格式](sequence-format.md)。
5. **交付任務端**：依任務 README 執行 `merge → split → stats → train`。

下方操作指令適用於短文本。Agent 執行時可使用 [dataset-onboarding](../.agents/skills/dataset-onboarding/SKILL.md) 準備短文本語料、[short-text-labeling](../.agents/skills/short-text-labeling/SKILL.md) 標註短文本，兩者都遵循本頁流程。

`data/common/` 放跨任務的下載與連線工具；`data/short_text/` 放短文本共用的標註選取、保存與驗收工具。各來源的清洗與準備實作仍放在 `data/sources/<dataset>/<task>/`，訓練流程由 `tasks/` 負責。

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
    └── annotation-pending.jsonl # 按需產生待標註清單（不提交 Git）
```

只建立來源實際支援的任務目錄。新增長文本流程時，在來源下建立與 `short_text/` 同層的 `long_text/`，由自己的 `prepare.py` 產出 `prepared.jsonl`。原始資料與完整結構不按任務複製。

長文本另保存 `long_text/annotations_candidate/<批次>.jsonl` 與整合結果 `long_text/annotations.jsonl`。候選批次保留歷史，整合結果可重建。各來源的匯入程式產生候選，共用整合程式放在 `data/long_text/`。

來源根目錄的 `prepare.py` 只負責選擇任務，不包含清洗或標註規則。執行 `uv run python -m data.sources.<dataset>.prepare --task short_text` 會轉交給 `short_text/prepare.py`，其餘參數原樣傳入。也可直接執行 `uv run python -m data.sources.<dataset>.short_text.prepare`；任務專用參數以此指令加上 `--help` 查看。

### `structured/` 中間結構（選用）

當來源原始檔為非結構化或複合格式（如 PTT 原始 HTML、網頁爬蟲、影視劇本字幕串）時，可建立 `structure.py` 將其解析為保留完整原文結構（如發文者、時間、段落、推文串）的中間 JSON 存入 `structured/`。此目錄具備可重建性，不提交 Git。

### 短文本準備流程

語料準備的內部清洗方式容許各來源因應原始格式彈性實作；`short_text/extract.py` 擷取與中間篩選為軟性建議流程。所有短文本來源對外遵守同一項硬性契約：最終由 `short_text/prepare.py` 驗收並輸出合規的 `short_text/prepared.jsonl`。

標準建議步驟如下（任務工具的指令形式為 `uv run python -m data.sources.<dataset>.short_text.<module>`）：

1. `short_text/extract.py`（建議）：從 `raw/` 或 `structured/` 產生 `short_text/candidates.jsonl`。每筆含 `text`、`source`（`dataset`、`record_id`）；來源有適用的固定切分時，也帶入 `source_split`。
2. 篩選（選用）：若推文或文本需經長度或品質篩選，可在中間執行，並在來源 README 記錄方式與決策檔。
3. `short_text/prepare.py`（必備）：輸出標準 `short_text/prepared.jsonl`，不呼叫模型。

prepared 的欄位、去重與切分要求見[短文本資料格式](short-text-format.md#preparedjsonl)。可參考 [Chinese EmoBank](sources/chinese_emobank/README.md) 的來源流程。

## 共通標註欄位

以下定義適用於兩種資料格式，欄位所在層級見各格式文件。情緒判讀依[分類定義與標註原則](../taxonomy/taxonomy-fine.md#標註原則)。

| 欄位               | 規則                                                                                                                                                                                                                            |
| ------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `labels`           | 非空、無重複的分類 ID 陣列，依指定分類版本的定義及互斥規則選標。                                                                                                                                                                |
| `taxonomy_version` | 標註使用的分類識別名稱，如 `fine`。                                                                                                                                                                                             |
| `verified`         | 布林值。依本專案分類標準覆核並認可整組標籤後才設為 `true`。官方人工標籤與 LLM 標註匯入時均為 `false`；human 不代表已完成專案覆核。                                                                                              |
| `evidence`         | LLM 必填，人工可選。指出各個已選標籤對應的原文與原因，或判為 `neutral`／`unknown` 的原因，不寫未選標籤的排除過程。人工改標時須同步修正或移除。                                                                                  |
| `labeler`          | 標籤產生者，含 `kind`（`llm` 或 `human`）、`model` 與 `reasoning`。LLM 填實際模型名稱，未設定 reasoning 時填 `null`；human 的 model、reasoning 都填 `null`。人工僅認可 LLM 答案時保留原 labeler，自行標註或改標籤才改為 human。 |
| `recorded_at`      | 保存工具產生的 UTC 時間，用於選取最新正式決策。舊紀錄可缺少。                                                                                                                                                                   |
| `change_reason`    | 本次新增、修訂或確認的原因，與標籤依據 evidence 不同。舊紀錄可缺少。                                                                                                                                                            |

## 決策歷史與保存規則

本節適用於短文本 annotations 歷史。長文本使用候選批次與整合結果，依[序列快照對齊](sequence-format.md#快照對齊與標註沿用)處理。

短文本 annotations 保留每次保存的完整決策，既有紀錄不覆寫，對齊單位依[短文本文字對齊](short-text-format.md#文字對齊與沿用)。

單純修改或刪除 prepared 資料不新增標註事件，完成新標註後才保存決策。

同組、同分類版本的最新決策依下列順序選取：

1. 有 `recorded_at` 時，選時間最大的一筆，不依檔案排列。相同時間出現兩筆紀錄會驗證失敗。
2. 整組都沒有時間時，選檔案中最後一筆。新舊混合時，有時間的紀錄優先。

`recorded_at` 由保存工具在鎖內產生 UTC 時間，精度為微秒，且晚於同組上一筆時間。系統時鐘相同或倒退時順延一微秒。批次不必提供時間，傳入的時間也不會被採用。舊紀錄原樣保留，不補猜時間或原因；沒有時間的歷史仍須保留原有順序。

`change_reason` 記錄為何新增或修改決策，與解釋標籤依據的 `evidence` 不同。修訂及人工確認必須透過 `--change-reason` 明確提供本次原因，套用整批；不同原因拆成不同批次。複製既有決策時，其 `change_reason` 不會被當成本次修訂理由。新分組未提供原因時，工具記為「新增標註決策」；來源匯入工具可提供固定、明確的匯入原因。

**保存結果時再決定要不要新增歷史**，短文本來源共用以下規則：

| 情況                                                 | 處理                                                                                    |
| ---------------------------------------------------- | --------------------------------------------------------------------------------------- |
| 該對齊單位與分類版本沒有決策                         | 新增。                                                                                  |
| `labels、labeler、verified、evidence` 與最新決策相同 | 略過；labels 順序、recorded_at、change_reason 不算差異。                                |
| 與最新決策不同                                       | 一般匯入整批報衝突；明確 `--revise` 才新增。                                            |
| 人工確認原答案                                       | `--confirm` 新增 verified=true 的完整決策，保留原標註者與答案。已確認且內容相同時略過。 |

保存時比較同一對齊單位的最新決策。原文未變、答案 A → B → A 時，最後一次 A 仍是新修訂。已人工確認的決策，修訂後也必須經人工確認。程式匯入原標籤不依 labeler 跳過，而是產生確定的結果後走保存比較，避免漏掉來源標籤變化或蓋掉人工修訂。

## 短文本操作

### 待標註清單

共用 [`annotation_pending.py`](short_text/annotation_pending.py) 依[短文本選取規則](short-text-format.md#文字對齊與沿用)產生工作清單，不呼叫模型，也不保存標籤：

```bash
# 只補標：不考慮模型差異
uv run python -m data.short_text.annotation_pending <dataset> \
  --taxonomy-version fine \
  --output data/sources/<dataset>/short_text/annotation-pending.jsonl

# 指定這次的模型：補標並挑出需要重標的資料
uv run python -m data.short_text.annotation_pending <dataset> \
  --taxonomy-version fine --model <model> --reasoning <setting> \
  --output data/sources/<dataset>/short_text/annotation-pending.jsonl
```

不設定 reasoning 時省略 `--reasoning`，表示 null。明確要求相同模型重跑時加 `--force`，並須指定 `--model`。程式回報 new、changed、relabel 與各類略過筆數，輸出只含 prepared 文字與來源，不附舊答案。若只處理部分資料，從清單取出本批即可；輸出路徑不得與 prepared 或正式 annotations 相同。

清單可重建，不參與合併，也不手動維護完成狀態。一般補標或換模型重標時，開始、接續及每批保存後，使用同一分類版本與 labeler 參數重新產生。即使清單過期，保存工具仍會核對目前 prepared 與正式決策。來源資料夾只保存工作清單，不另設 pending 程式。

`--force` 是本次主動重跑的選取：先固定清單並拆成批次，每批只處理一次。強制重標的執行進度以本次批次管理，不能反覆重建全量強制清單，因為相同答案不會新增決策，正式歷史也不記錄每次模型呼叫。

### 批次保存與唯讀驗收

批次結果須包含**標註時實際閱讀的原文**，不得只保存 Id 和標籤再補上目前 prepared 文字。每批可只涵蓋部分紀錄，使用[短文本 annotations 格式](short-text-format.md#annotationsjsonl)，或由來源匯入工具轉換。

保存工具驗證整批格式、指定分類版本的標籤、互斥規則、目前原文與決策衝突。本批有錯就不寫入；通過後保留既有位元組並追加新決策，以加鎖和原子替換避免留下半批結果。

標準格式使用 [`annotation_decisions.py`](short_text/annotation_decisions.py)：

```bash
# 一般匯入：新增文字群組，保留已有答案
uv run python -m data.short_text.annotation_decisions <dataset> batch.jsonl --taxonomy-version fine

# 明確改標：也可包含本次首次標註的紀錄
uv run python -m data.short_text.annotation_decisions <dataset> batch.jsonl \
  --taxonomy-version fine --revise --change-reason "更換模型重新標註"

# 人工確認：batch.jsonl 保留最新答案與 labeler，只將 verified 改為 true
uv run python -m data.short_text.annotation_decisions <dataset> batch.jsonl \
  --taxonomy-version fine --confirm --change-reason "人工核對原文與標籤"
```

`--confirm` 要求同組、同分類版本已有決策。工具不執行情緒判斷，也不自動將驗證成功的結果設為 `verified: true`。各來源的批次格式與匯入方式見來源 README。

保存預設使用 `fine` 與 `taxonomy/taxonomy-fine.jsonl`。其他版本在 pending 選取與保存時，都必須同時指定 `--taxonomy-version` 與同一份分類定義 `--taxonomy <JSONL>`，批次每筆也須標明該版本。共用載入器在選取前檢查分類檔存在、標籤 ID 唯一、label_kind 與 exclusive 合法，並驗證該版本的既有決策，通過後才產生工作清單。分類定義沿用 taxonomy JSONL 的 id、label_kind 與 exclusive 格式，不可只更名就假設版本相容。

`uv run python -m data.short_text.annotation_inspect <dataset>` 進行目前短文本訓練採用的 `fine` 驗收：所有歷史行驗證格式，fine 歷史另驗證標籤與互斥規則，再檢查 prepared 覆蓋及訓練映射。其他分類版本不參與 fine 合併，標籤在其保存時依指定分類檔驗證。缺少決策與只有其他文字的 Id 分別列為 missing、changed。加上 `--record-id <Id>` 可查看目前文字群組的最新 fine 決策與修訂次數。

## 保存原則

- 原始資料存於各來源 `raw/`，保留來源原貌，不提交 Git。可由檔案網址取得的來源以 `source.json` 記錄網址與校驗碼；其他來源依其 README 記錄取得方式。
- 語料 candidates、待標註清單與 prepared 不提交 Git。
- 長文本 annotations_candidate 標註批次與整合後 annotations 不提交 Git。候選批次中的 LLM 標註與人工修訂須另行備份；整合結果可由 prepared 與候選批次重建。
- 短文本 annotations 一般來源可提交 Git。PTT 的文章、推文與標註不提交 Git，須另行備份。其餘未提交的資料需要跨環境保留時也須備份。
- 資料取得狀態與限制以[來源總表](text-source-acquisition-plan.md)為準。

個別來源的檔案安排與操作方法，見其來源目錄下的說明或程式。
