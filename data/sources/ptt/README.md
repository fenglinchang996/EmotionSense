# PTT 資料

本目錄保存 PTT 公開看板的爬取程式、原始網頁與續抓進度。資料是否採用、取得狀態與使用限制見[來源總表](../../text-source-acquisition-plan.md)。

## 檔案用途

| 位置 | 用途 | 保存方式 |
| --- | --- | --- |
| `boards.csv`、`categories.csv` | 看板清單與分類樹；由 `list_boards.py` 更新 | Git 追蹤 |
| `raw/<看板>/<文章 ID>.html` | 文章原始 HTML；路徑可還原文章網址，不另存逐篇下載紀錄 | 保留，不提交 Git |
| `state/catalog/`、`state/<看板>/` | 分類頁與編號列表頁快取，供續抓或避免重複請求 | 保留，不提交 Git |
| `crawl-manifest.json` | 各看板、頁面與文章的爬取進度 | Git 追蹤；清理匯出檔時不要刪除或重建 |
| `structured/<看板>/<文章 ID>.json` | 從原始 HTML 解析出的逐篇文章 | 可重建，不提交 Git |
| `short_text/candidates.jsonl` | 從所有逐篇 JSON 收集的短文本推文 | 可重建，不提交 Git |
| `short_text/annotation-pending.jsonl` | 與既有情緒決策比對後，尚待 LLM 標註的 prepared 紀錄 | 可重建，不提交 Git |
| `short_text/prepared.jsonl` | 經長度、格式檢查與精確去重後，供短文本任務使用的文字與來源 Id | 可重建，不提交 Git |
| `short_text/annotations.jsonl` | LLM 情緒標註決策歷史 | 本機保留，另行備份，不提交 Git |

`crawl-manifest.json` 以「看板 → 頁碼 → 文章 ID」記錄進度。頁面狀態為 `partial` 或 `complete`；文章狀態為 `pending`、`structured`、`excluded`、`raw_only`、`unavailable`（HTTP 404／410）或 `failed`。`fetched_at` 是實際下載 HTML 的時間，未知時為 `null`。爬蟲每處理一篇就寫回進度，停止後可接續。

## 看板盤點與選板

2026-10-20 沿[PTT 官方分類目錄](https://www.ptt.cc/cls/1)逐層讀取，取得 1,179 個分類頁與 13,285 個不重複看板。[`boards.csv`](boards.csv)記錄板名、站方分類與描述、分類路徑及網址；[`categories.csv`](categories.csv)保留分類樹。執行 `uv run python -m data.sources.ptt.list_boards` 可重新盤點，分類頁 HTML 快取於 `state/catalog/`，不另存逐頁 metadata JSON。清單只涵蓋目錄中公開可見的看板；列入目錄不代表仍活躍。

以下為後續可討論的看板，分組只表示可能涵蓋的題材：

| 目的 | 候選看板 |
| --- | --- |
| 個人經驗與關係 | `Diary`、`WomenTalk`、`Boy-Girl`、`marriage`、`BabyMother` |
| 學習與工作 | `study`、`Examination`、`Salary`、`Tech_Job` |
| 健康與身心 | `Health`、`Psychiatry`、`MuscleBeach` |
| 評論與消費 | `Food`、`book`、`movie`、`C_Chat`、`MobileComm` |
| 創作與抒情 | `prose`、`novel`、`poem`、`marvel` |
| 運動與旅行 | `Baseball`、`Japan_Travel`、`travel` |
| 科技、科學與環境 | `PC_Shopping`、`EarthScience`、`Ecophilia` |
| 財務與公共辯論 | `Stock`、`Policy`、`HatePolitics`、`Gossiping` |
| 強烈情緒的補充 | `Hate`、`Sad` |

這些看板尚未逐一檢查原創長文比例、文章可取得性或使用條件。`Hate`／`Sad` 可能偏向特定情緒；`Gossiping`／`HatePolitics` 可能有較多新聞、轉貼與爭論。後續先少量檢視文章，再依[文本收集範圍](../../text-collection-scope.md)決定爬取名單。

## 操作

在專案根目錄執行：

```bash
uv run python -m data.sources.ptt.crawl --board Diary --direction older --pages 5
uv run python -m data.sources.ptt.crawl --board Diary --direction newer --pages 5
uv run python -m data.sources.ptt.structure
uv run python -m data.sources.ptt.short_text.extract
uv run python -m data.sources.ptt.prepare --task short_text
uv run python -m data.common.annotation_pending ptt --taxonomy-version fine \
  --output data/sources/ptt/short_text/annotation-pending.jsonl
```

新看板先讀一次首頁以取得編號頁。`older` 先補未完成或缺漏的頁，再往舊頁前進；`newer` 重新讀目前最大頁碼，然後檢查較新的頁。`--pages` 是每板本次處理的頁數（1–100 頁），選中的頁會處理所有文章。`--page` 重新讀指定頁；搭配 `--retry-failed` 重試該頁先前 `failed` 或 `raw_only` 的文章。`state/` 內已有的舊頁快取會重用，最新頁則會重新下載；日期不作篩選或續抓條件。

`structure.py` 可離線重跑解析。

`short_text/extract.py` 每次重讀所有 `structured/<看板>/<文章 ID>.json`，將各文章的推文寫入單一 `short_text/candidates.jsonl`。同篇文章中，原始位置相鄰且帳號相同的推文一律合併，不以時間限制。缺少帳號、空白或純網址行會中斷合併，且不輸出。合併後若整筆文字只含數字、標點符號與空白，也不輸出；數字與標點依 Unicode 類別判斷。同一人連續推文中的數字或標點行若與文字合併，則原樣保留。合併文字以換行保留原推文交界，`text` 不加入推噓標記、帳號或時間。

`source.record_id` 以斜線分隔看板、文章 ID、原始 `pushes` 的零起算 index、帳號與時間。例如 `Boy-Girl/M.1790989934.A.5C2/push-00187-00189/u-rogergon/t-10071120-10071121` 表示第 187–189 行，首末時間分別為 10/07 11:20 與 10/07 11:21。單行只寫一個 index 與時間；缺少帳號或時間時以 `unknown` 表示。原始時間沒有年份，index 不因篩除其他推文而重排。相同文字可在 candidates 中有不同 Id，供回查各次出現位置。

`short_text/prepare.py` 直接讀取 candidates，不呼叫模型。PTT 短文本以 100 字元為上限，計算時不含推文交界的換行。超長或含替代字元 `�` 的文字不輸出；相同文字依候選檔順序只保留第一筆來源 Id。超長文字仍留在 candidates 供回查。準備結果只有 `text` 與 `source`，不含 F／G／T 或情緒標籤。截斷或語境不足造成的情緒難以判斷，留待後續標註依 taxonomy 的 `unknown` 定義處理。

PTT 使用[共用待標註清單工具](../../README.md#待標註清單)，輸出至 `short_text/annotation-pending.jsonl`。上方指令只補齊 fine 缺漏；指定模型重標時加上本次的 `--model` 與 `--reasoning`，每批完成後以相同參數重建清單。

從清單取出本批文字交由人或指定 LLM 標註，將結果保存為 `short_text/annotation-batch.jsonl`，格式依[正式決策格式](../../README.md#短文本情緒標註決策)。完成本批後執行：

```bash
uv run python -m data.common.annotation_decisions ptt data/sources/ptt/short_text/annotation-batch.jsonl
uv run python -m data.common.annotation_inspect ptt
uv run python -m data.common.annotation_pending ptt --taxonomy-version fine \
  --output data/sources/ptt/short_text/annotation-pending.jsonl
```

第一步保存本批決策，第二步唯讀驗收，第三步重建剩餘工作清單。批次檔不參與訓練，可在成功保存後換成下一批。需要改標或人工確認時，使用[共用決策操作](../../README.md#批次保存與唯讀驗收)。

## 擷取範圍與限制

爬蟲只處理公開頁，同站請求間隔預設 1.2 秒、至少 1 秒；遇 HTTP 403／429 停止，不繞過登入或封鎖。列表頁有連結的文章都嘗試下載；沒有連結的刪文直接略過。`Re:` 回文、公告等標題保留 HTML，但不產生逐篇 JSON；其他文章若解析失敗，原始 HTML 仍保留並記錄狀態。

解析結果包含標題、作者、時間、主文、推文與 `is_reply`，不包含站方頁尾的 IP；`push.time` 保留原始月日與時分。JSON 省略由來源目錄可知的來源欄位，跨來源整合時再加入。原始 HTML 仍可能含 IP，逐篇 JSON 與推文 Id 仍含帳號；對外釋出資料前須檢查可識別資訊。
