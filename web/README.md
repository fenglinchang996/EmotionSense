# EmotionSense 前端

本目錄為 EmotionSense 網站前端，使用 React、TypeScript、Vite、Tailwind CSS 與 `@litert-lm/core`。

完整腳本定義見 [package.json](package.json)，在專案根目錄可透過 `pnpm --dir web <script>` 執行（常用：`dev`、`build`、`lint`、`format`、`format:check`、`gen:api-types`）。

## 開發細節

- **API 代理與型別同步**：開發模式代理見 [vite.config.ts](vite.config.ts)。修改後端 [api/schemas.py](../api/schemas.py) 後，執行 `pnpm --dir web gen:api-types` 更新 `src/api.generated.ts`，請勿手動編輯該檔。
- **輸入上限**：前端向 `/api/v1/meta` 取得後端 `limits`，在伺服器與本機模式送出前皆會驗證（見 [validateInput.ts](src/utils/validateInput.ts)）。
- **瀏覽器端編碼（「本機」模式）**：[embeddingWorker.ts](src/lib/embeddingWorker.ts) 在 Web Worker 載入輕量版 EmbeddingGemma 2（設定見 [embeddingConfig.ts](src/lib/embeddingConfig.ts)）並快取於瀏覽器 Cache Storage，僅將向量送至後端分類。
