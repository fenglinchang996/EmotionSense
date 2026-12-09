# PTT 資料

本目錄保存 PTT 公開看板的爬取程式、原始 HTML、解析工具與續抓進度。整體採用狀態與限制見[來源總表](../../text-source-acquisition-plan.md)。

## 檔案用途

| 位置 | 用途 | 保存方式 |
| --- | --- | --- |
| `boards.csv`、`categories.csv` | 看板清單與分類樹（由 `list_boards.py` 更新） | Git 追蹤 |
| `raw/<看板>/<文章 ID>.html` | 文章原始 HTML（路徑即可還原網址） | 保留，不提交 Git |
| `state/catalog/`、`state/<看板>/` | 分類頁與列表頁快取，供續抓與減少重複請求 | 保留，不提交 Git |
| `crawl-manifest.json` | 各看板、頁面與文章的爬取進度 | Git 追蹤（清理產物時勿刪） |
| `parsed/<看板>/<文章 ID>.json` | 從原始 HTML 解析出的逐篇文章 | 可重建，不提交 Git |

`crawl-manifest.json` 以「看板 → 頁碼 → 文章 ID」追蹤進度：頁面狀態為 `partial` 或 `complete`；文章狀態為 `pending`、`parsed`、`excluded`、`raw_only`、`unavailable`（HTTP 404／410）或 `failed`。爬蟲每處理完一篇就寫回進度，中斷後可直接接續。

## 看板盤點與選板

2026-10-20 沿 [PTT 官方分類目錄](https://www.ptt.cc/cls/1)抓取公開可見看板，共整理 1,179 個分類頁與 13,285 個看板，存入 [`boards.csv`](boards.csv) 與 [`categories.csv`](categories.csv)。執行 `uv run python -m data.sources.ptt.list_boards` 可重新盤點（分類頁 HTML 快取於 `state/catalog/`）。

依[文本收集範圍](../../text-collection-scope.md)初步擬定的候選看板方向如下，實際爬取前再抽看各板原創長文比例與使用條件：

| 題材方向 | 候選看板 |
| --- | --- |
| 個人經驗與關係 | `Diary`、`WomenTalk`、`Boy-Girl`、`marriage`、`BabyMother` |
| 學習與工作 | `study`、`Examination`、`Salary`、`Tech_Job` |
| 健康與身心 | `Health`、`Psychiatry`、`MuscleBeach` |
| 評論與消費 | `Food`、`book`、`movie`、`C_Chat`、`MobileComm` |
| 創作與抒情 | `prose`、`novel`、`poem`、`marvel` |
| 運動與旅行 | `Baseball`、`Japan_Travel`、`travel` |
| 科技、科學與環境 | `PC_Shopping`、`EarthScience`、`Ecophilia` |
| 財務與公共辯論 | `Stock`、`Policy`、`HatePolitics`、`Gossiping` |
| 強烈情緒補充 | `Hate`、`Sad` |

## 操作指令

在專案根目錄執行：

```bash
uv run python -m data.sources.ptt.crawl --board Diary --direction older --pages 5
uv run python -m data.sources.ptt.crawl --board Diary --direction newer --pages 5
uv run python -m data.sources.ptt.parse
```

- **方向與頁數**：新看板會先讀首頁取得最新頁碼。`older` 會先補齊未完成或缺漏頁，再往舊頁抓；`newer` 會重讀目前最大頁碼並往新頁抓。`--pages` 指定每次處理頁數（1–100），舊頁優先重用 `state/` 快取，最新頁則重新下載。
- **單頁重試**：`--page` 重讀指定頁，搭配 `--retry-failed` 可重試該頁先前 `failed` 或 `raw_only` 的文章。
- **離線解析**：`parse.py` 可直接重跑本地 `raw/` HTML 解析。

測試指令：

```bash
uv run python -m unittest data.sources.ptt.test_crawl data.sources.ptt.test_parse
```

## 擷取範圍與隱私注意

- 爬蟲僅抓取公開頁面，同站請求間隔預設 1.2 秒（下限 1 秒），遇 HTTP 403／429 即停止。
- 列表頁有連結的文章都會下載，已刪除的無連結項目略過；`Re:` 回文與公告保留 HTML 但不輸出逐篇 JSON。
- 解析後的 JSON 包含標題、作者、時間、主文、推文與 `is_reply`，已省略站方頁尾 IP（`push.time` 保留原月日與時分）。原始 HTML 仍含 IP，逐篇 JSON 亦含發文與推文帳號，對外釋出前須處理可識別資訊。
