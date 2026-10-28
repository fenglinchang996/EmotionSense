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
| `exports/<看板>.jsonl` | 按需從逐篇 JSON 彙整的逐板匯出檔 | 可重建，不提交 Git |
| `candidates/short-text.jsonl` | 從所有逐篇 JSON 收集、待篩選的短文本推文 | 可重建，不提交 Git |
| `candidates/screening-decisions.jsonl` | 按候選 Id 保存 Ollama 的保留、排除與不確定判斷及當時文字 | 保留供續跑，不提交 Git |

`crawl-manifest.json` 以「看板 → 頁碼 → 文章 ID」記錄進度。頁面狀態為 `partial` 或 `complete`；文章狀態為 `pending`、`structured`、`excluded`、`raw_only`、`unavailable`（HTTP 404／410）或 `failed`。`fetched_at` 是實際下載 HTML 的時間，未知時為 `null`。爬蟲每處理一篇就寫回進度，停止後可接續；`bundle.py` 不讀寫這份紀錄。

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
uv run python -m data.sources.ptt.bundle
uv run python -m data.sources.ptt.extract
uv run python -m data.sources.ptt.screen_candidates --show-prompt
uv run python -m data.sources.ptt.screen_candidates --status
uv run python -m data.sources.ptt.screen_candidates --limit 20
```

新看板先讀一次首頁以取得編號頁。`older` 先補未完成或缺漏的頁，再往舊頁前進；`newer` 重新讀目前最大頁碼，然後檢查較新的頁。`--pages` 是每板本次處理的頁數（1–100 頁），選中的頁會處理所有文章。`--page` 重新讀指定頁；搭配 `--retry-failed` 重試該頁先前 `failed` 或 `raw_only` 的文章。`state/` 內已有的舊頁快取會重用，最新頁則會重新下載；日期不作篩選或續抓條件。

`structure.py` 可離線重跑解析；`bundle.py` 只讀 `structured/`，依文章 ID 排序輸出每篇一行的 JSONL 至 `exports/`。新增文章後可重跑匯出。JSONL 不做清理、標註或句子切分，不能直接當作訓練資料。

`extract.py` 每次重讀所有 `structured/<看板>/<文章 ID>.json`，將各文章的推文寫入單一 `candidates/short-text.jsonl`。同篇文章中，原始位置相鄰、帳號相同，且每兩行顯示時間相同或相差 1 分鐘時合併。這是逐對判斷，連續多行的首尾可相差超過 1 分鐘。缺少帳號或時間、空白或純網址行會中斷合併；空白及純網址行不輸出。合併文字以換行保留原推文交界。`text` 只取 `push.content`，不加入推噓標記、帳號或時間。

`source.record_id` 由看板、文章 ID 與原始 `pushes` 的零起算 index 組成。單行以 `push-00187` 命名，合併第 187–189 行以 `push-00187-00189` 命名；篩除其他推文也不重排 index。相同文字可在 candidates 中有不同 Id，供回查各次出現位置。此檔尚未經 LLM 篩選，不是 `prepared/short-text.jsonl`。

`screen_candidates.py` 只把每種尚無決定的不重複候選文字送給本機 Ollama 判斷，請求內以臨時序號對應結果，不提供含看板名稱的來源 Id、前後文、帳號或時間。預設模型為 `muse-glimmer:30b-mlx`，固定提示詞可用 `--show-prompt` 查看。此篩選位於 PTT 的 `extract.py` 與後續 `prepare.py` 之間。

- 每個候選 Id 保存一筆決定及當時完整文字；相同文字只呼叫模型一次，其他 Id 沿用該決定。新增文章若出現已判過的文字也直接沿用；`uncertain` 視為已處理。
- 每批結果立即寫入 `screening-decisions.jsonl`。重新擷取後，同 Id、同文字不重判；Id 不變但文字變動，或產生新 Id 且文字未判過時，才呼叫模型。新 Id 的文字若已有決定，直接沿用。舊 Id 消失則保留歷史紀錄，但不算目前有效的判斷。`--status` 只統計差異，不寫入檔案或呼叫模型。
- 篩選必須指定 `--limit N` 或 `--all`，避免意外啟動全量。預設一次只送一批、每批最多 8 種文字、逾時 300 秒、context 8192、高量思考。可用 `--batch-size`、`--timeout`、`--num-ctx`、`--thinking`、`--pause` 控制負載，停止後可續跑。格式不正確或輸出長度不足時，程式會縮小批次重試。

## 擷取範圍與限制

爬蟲只處理公開頁，同站請求間隔預設 1.2 秒、至少 1 秒；遇 HTTP 403／429 停止，不繞過登入或封鎖。列表頁有連結的文章都嘗試下載；沒有連結的刪文直接略過。`Re:` 回文、公告等標題保留 HTML，但不產生逐篇 JSON；其他文章若解析失敗，原始 HTML 仍保留並記錄狀態。

解析結果包含標題、作者、時間、主文、推文與 `is_reply`，不包含站方頁尾的 IP；`push.time` 保留原始月日與時分。JSON 省略由來源目錄可知的來源欄位，跨來源整合時再加入。原始 HTML 仍可能含 IP，逐篇 JSON 仍含作者與推文者帳號；後續清理或標註前須處理個資。
