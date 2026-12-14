# EmotionSense 前端

本目錄為 EmotionSense 網站前端，使用 React、TypeScript、Vite、Tailwind CSS 與 `@litert-lm/core`。

## 常用指令

在 `web/` 目錄下執行（或於根目錄加上 `pnpm --dir web`）：

| 指令                 | 說明                                                                                   |
| -------------------- | -------------------------------------------------------------------------------------- |
| `pnpm install`       | 安裝前端依賴                                                                           |
| `pnpm dev`           | 啟動 Vite 開發伺服器（`/api` 自動代理至 `http://127.0.0.1:8000`）                      |
| `pnpm build`         | TypeScript 型別檢查並建置至 `web/dist/`（由 FastAPI 提供靜態檔）                       |
| `pnpm lint`          | 執行 `oxlint` 檢查                                                                     |
| `pnpm format`        | 使用 `oxfmt` 格式化                                                                    |
| `pnpm format:check`  | 檢查格式是否符合 `oxfmt` 規則                                                          |
| `pnpm gen:api-types` | 由後端 [api/export_schema.py](../api/export_schema.py) 重新產生 `src/api.generated.ts` |

## 開發細節

- **API 代理與型別同步**：開發模式代理設定見 [vite.config.ts](vite.config.ts)。修改後端 [api/schemas.py](../api/schemas.py) 後，執行 `pnpm gen:api-types` 即可更新 `src/api.generated.ts`（請勿手動編輯該檔案）。
- **輸入上限**：前端透過 `/api/v1/meta` 取得後端的 `limits`（句數、單句字數與說話者長度上限），在伺服器端與瀏覽器端編碼模式下皆於送出前驗證（見 [src/utils/validateInput.ts](src/utils/validateInput.ts)）。
- **瀏覽器端編碼**（介面上的「本機」模式）：[src/lib/embeddingWorker.ts](src/lib/embeddingWorker.ts) 使用 `@litert-lm/core` 在 Web Worker 內執行輕量版 EmbeddingGemma 2，模型檔案設定於 [src/lib/embeddingConfig.ts](src/lib/embeddingConfig.ts) 並快取於瀏覽器 Cache Storage，切換為此模式時只傳送嵌入向量至後端分類端點。
