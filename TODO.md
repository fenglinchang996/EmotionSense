# 待辦清單

各區塊內依優先順序由上而下排列，調整重要性時直接移動列的位置。每個項目以 ID 識別，ID 不隨順序改變。完成的項目直接刪除，細節交由 Git 歷史保存。

## 處理流程

一次處理一個項目，直接在 `main` 上進行並遵守 [AGENTS.md](AGENTS.md)：

1. **對齊計畫**：先列出預計修改的檔案、做法與關鍵取捨，確認由 Agent 實作或引導使用者修改。
2. **精簡實作**：避免過度設計（資安或成本考量除外），不擅自更動計畫外的檔案或新增未約定的測試。
3. **檢視與收尾**：改完保留在工作目錄並跑必要檢查（lint／build 等），待使用者看完 `git diff` 確認後再 commit 並刪除本檔對應項目。

## 應補上

| ID                     | 項目                   | 完成條件                                                                                                                                        | 相關位置                                                                                                       |
| ---------------------- | ---------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------- |
| `tech-stack`           | 技術棧總覽             | 在 README 補上精簡的 Tech Stack 說明（模型與訓練、後端、前端、部署）。                                                                          | [README](README.md)                                                                                            |
| `ablation`             | 消融實驗               | 完成消融實驗以量化上下文（`use_context`）與 `speaker_bias` 的貢獻。                                                                             | [長文本任務](tasks/long_text/README.md)、[短文本任務](tasks/short_text/README.md)                              |
| `results-summary`      | 評估方式與詳細實驗結果 | 參考簡報整理完整評估文件，說明評估方式（正樣本權重、門檻、Micro／Macro 指標）與三個模型的詳細實驗結果（含分資料集拆解、加權與門檻比較）。       | [任務文件](tasks/README.md)、[長文本任務](tasks/long_text/README.md)、[短文本任務](tasks/short_text/README.md) |
| `human-gold`           | 人工校對的標準答案     | 各來源抽樣人工校對（`verified: true`），回報 LLM 標註與人工的一致率，並以校對子集重算模型指標。                                                 | [標註與整合流程](data/annotation/README.md)                                                                    |
| `artifact-provenance`  | 部署模型檔可追溯       | 記錄 `final/` 各 checkpoint 對應的訓練紀錄與 SHA-256，以及產生部署用 artifacts 的步驟。                                                         | [Dockerfile](Dockerfile)、[任務文件](tasks/README.md)                                                          |
| `example-inputs`       | 範例輸入               | 三個入口各提供 1–2 組可一鍵帶入的範例，讓訪客打開 Demo 即可體驗。                                                                               | [web/](web/)                                                                                                   |
| `ci`                   | CI 補上後端檢查        | 在 GitHub Actions 執行既有 Python 單元測試，並檢查 `api.generated.ts` 與後端 schema 一致。                                                      | [ci.yml](.github/workflows/ci.yml)、[pyproject.toml](pyproject.toml)、[web/package.json](web/package.json)     |
| `test-suite`           | 完整測試               | 補齊後端與核心模組單元測試（API schema／422 驗證、資料管線、工具函式）與前端 `validateInput`、`splitArticle` 單元測試，文件寫出統一的測試指令。 | [pyproject.toml](pyproject.toml)、[api/](api/)、[web/src/utils/](web/src/utils/)                               |
| `transformers-upgrade` | 升級 `transformers`    | 升級至 5.25.0 以上以修補高風險漏洞（GHSA-p9cj-vqc4-6qf6），並比較升級前後的 embedding 與三個模型的預測結果。                                    | [pyproject.toml](pyproject.toml)、[uv.lock](uv.lock)、[tasks/](tasks/)                                         |

## 可強化

### 資料與模型

| ID                    | 項目                   | 說明                                                                                                                                                              |
| --------------------- | ---------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `zh-train-data`       | 中文訓練資料           | 接入 PTT、CPED（簡轉繁，不作臺灣繁中測試集）、BRIGHTER `chn`。                                                                                                    |
| `baselines`           | 對照基準               | 與微調 XLM-R／BERT、LLM 零樣本比較準確度、成本與速度。                                                                                                            |
| `per-class-threshold` | 逐類門檻               | 在 dev 上逐類調整門檻，改善 desire、disappointment 等少數類別的召回率。                                                                                           |
| `pipeline-audit`      | 管線檢查與標註抽查 CLI | 將 `data/annotation` 與 `tasks` 固定檢查（筆數、雜湊、對照 `final/` 評估比較表）與高階模型抽樣覆核標註偏移整合成單一指令輸出摘要報告，降低人工與 Agent 檢視成本。 |

### 網站與產品

| ID                 | 項目             | 說明                                                                                                       |
| ------------------ | ---------------- | ---------------------------------------------------------------------------------------------------------- |
| `emotion-timeline` | 情緒走勢圖       | 文章與對話以逐句時間軸呈現情緒變化。                                                                       |
| `privacy-notice`   | 隱私說明         | 在介面標示瀏覽器端編碼模式下原文不離開瀏覽器。                                                             |
| `browser-only`     | 純瀏覽器推論     | 分類模型轉為 LiteRT.js 或 ONNX，可完全不依賴後端。                                                         |
| `naming`           | 命名統一         | 統一 API `snippet`、任務 `short_text` 與介面「短句」的命名。                                               |
| `meta-context`     | 拆分 MetaContext | 將 `/api/v1/meta` 從 `EmbeddingContext` 拆為獨立的 `MetaContext`，讓輸入上限等全站規格不綁定於 embedding。 |

### 部署與維運

| ID                 | 項目             | 說明                                                        |
| ------------------ | ---------------- | ----------------------------------------------------------- |
| `health-coldstart` | 健康檢查與冷啟動 | 新增健康檢查端點，評估 Cloud Run 最小執行個體數或縮小映像。 |
| `auto-deploy`      | 自動部署         | 以 GitHub Actions 取代手動執行 `deploy.sh`。                |
| `monitoring`       | 監控             | 基本的流量、延遲與錯誤監控。                                |

### 作品集

| ID             | 項目     | 說明                                                       |
| -------------- | -------- | ---------------------------------------------------------- |
| `tech-article` | 技術文章 | 介紹分類設計、LLM 標註流程、說話者關係偏置與瀏覽器端編碼。 |
