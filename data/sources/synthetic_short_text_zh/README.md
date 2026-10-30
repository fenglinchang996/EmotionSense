# 繁體中文合成短文本（`synthetic_short_text_zh`）

本來源以四維正交矩陣（種子標籤 × 文本格式 F × 文類 G × 主題 T × 表達顯隱度）合成繁體中文短文本，用來補足稀有情緒類別樣本，並消除 [EmbeddingGemma 2](../../../utils/embeddinggemma.py) 語義向量中的主題與情緒糾纏。

分類定義見 [`taxonomy/taxonomy-fine.jsonl`](../../../taxonomy/taxonomy-fine.jsonl)，收集範圍三軸代碼見 [`data/text-collection-scope.md`](../../text-collection-scope.md)，標註決策規範見[資料目錄](../../README.md#短文本情緒標註決策)。

## 目錄與檔案結構

```text
data/sources/synthetic_short_text_zh/
├── README.md                    # 合成方法、欄位契約與擴充流程（本檔）
├── prepare.py                   # 以 --task 選擇準備流程
├── raw/                         # 原始藍圖與定向生成批次（不提交 Git）
│   ├── blueprints/
│   │   └── batch_01.jsonl ...   # 各批次生成規格與既有文本避重清單
│   ├── batches/
│   │   └── batch_01.jsonl ...   # 定向生成的原始紀錄
│   └── blind_annotations/
│       └── part_01.jsonl ...    # 盲測標註批次
└── short_text/
    ├── blueprint.py            # 盤點既有資料並產生正交抽樣藍圖
    ├── extract.py              # 驗證原始批次並產生候選檔
    ├── prepare.py              # 驗收候選文字並輸出 prepared
    ├── export_scope.py         # 匯出獨立 F／G／T 檔
    ├── verify.py               # 唯讀檢查對齊與種子標籤命中率
    ├── candidates.jsonl
    ├── prepared.jsonl
    ├── annotations.jsonl
    └── scope/
```

## 四維正交矩陣設計

### 1. 種子標籤與批次分組（58 類）

初期基準規模為 **1,200 筆**，分為 15 個批次（`batch_01` 至 `batch_15`，每批 80 筆）：

- **56 個情緒與輔助標籤**（`batch_01`–`batch_14`，每批 4 類）：每類作為主種子（`seed_label`）生成 20 筆，共 1,120 筆。相近易混淆標籤編入同一批次或相鄰批次，對照 `boundary_zh` 撰寫。
- **`neutral`（50 筆，`batch_15`）**：跨 `T01`–`T14` 的客觀敘述。包含表面帶有情緒詞彙、實為客觀描述他人感受或事件狀態的對照樣本（測試表達者辨識）。
- **`unknown`（30 筆，`batch_15`）**：包含文字截斷片段（`F09`）與缺乏上下文而無法分辨字面情緒或反諷的句子（`F01`／`F02`）。

### 2. 格式與長度梯度（`length_tier` 與 `scope.formats`）

每類情緒的 20 筆樣本按固定比例分配長度，控制在 5 句、200 字以內：

| `length_tier` | `scope.formats` | 句數與字數範圍    | 占比                 | 典型語境                             |
| ------------- | --------------- | ----------------- | -------------------- | ------------------------------------ |
| `short`       | `["F01"]`       | 1 句，6–20 字     | 25%                  | 論壇推噓文、通訊軟體單句訊息、短感嘆 |
| `medium`      | `["F01"]`       | 1 句，21–50 字    | 35%                  | 交代完整因果或當下反應的獨立單句     |
| `multi`       | `["F02"]`       | 2–4 句，51–160 字 | 40%                  | 社群短貼文、店家與影劇短評、生活日記 |
| `fragment`    | `["F09"]`       | 1 句，4–25 字     | 專用於部分 `unknown` | 語句截斷或省略關鍵主詞與前因的殘片   |

### 3. 主題與文類正交化（`scope.topics` 與 `scope.genres`）

- **主題（`T01`–`T14`）**：`short_text/blueprint.py` 以輪轉演算法將 14 個主題均勻分配至各個 `seed_label`。同一個主題必然同時擁有正向、負向、認知與中性樣本，使分類器無法靠主題關鍵字作弊。
- **文類（`G01`–`G07`）**：依語境輪轉分配個人經驗（`G01`）、評價與立場（`G02`）、虛構敘事與台詞（`G03`）、自然交談（`G04`）、討論與辯論（`G05`）、報導與說明（`G06`）及抒情韻文（`G07`）。
- **生成藍圖**：格式、文類與主題由藍圖預先指定，用於生成時控制分布；不傳入 prepared 或標註檔。

### 4. 表達顯隱度（`style`）

- `explicit`（直述型，35%）：自然使用情緒詞或感嘆詞直接抒發。
- `implicit`（情境與行為描寫型，45%）：**禁止出現該種子標籤的字面名稱**，改以生理反應、動作細節或處境陳述呈現感受。
- `colloquial`（臺灣日常與網路口語型，20%）：使用當代臺灣繁中口語、倒裝或社群慣用表達。

## 欄位契約與 `record_id` 規則

- **`record_id` 格式**：`syn-<topic>-<genre>-<NNNN>`（如 `syn-t02-g01-0684`、`syn-t01-g01-0001`）。以小寫主題代碼與文類代碼加上四位全域流水號組成（`0001`–`1200`，增量擴充時從已生成資料與既有藍圖的最大流水號 + 1 接續編號）。此編碼兼具語意可讀性與一對一溯源能力，同時避免在 `short_text/prepared.jsonl` 中洩漏情緒標籤名稱，確保下游重標維持真正的盲測。
- **`raw/batches/batch_XX.jsonl` 格式**：

```json
{
  "record_id": "syn-t02-g01-0684",
  "batch_id": "batch_09",
  "seed_label": "remorse",
  "length_tier": "multi",
  "style": "implicit",
  "scope": {
    "formats": ["F02"],
    "genres": ["G01"],
    "topics": ["T02"],
    "classified_by": { "formats": "rule", "genres": "rule", "topics": "rule" }
  },
  "text": "剛剛對媽媽吼完甩門出去，回頭看到流理台上還放著她特地幫我留的熱湯。我到底在發什麼瘋，真想打自己一巴掌。"
}
```

- **`short_text/candidates.jsonl` 格式**：`short_text/extract.py` 去除生成藍圖欄位，只保留 `text` 與 `source`。
- **`short_text/prepared.jsonl` 格式**：`short_text/prepare.py` 保留候選的 `text` 與 `source`，供下游盲測重標與訓練讀取。
- **`short_text/scope/short-text-scope.rule.jsonl` 格式**：需要查看生成藍圖的 F／G／T 分布時，執行 `uv run python -m data.sources.synthetic_short_text_zh.short_text.export_scope`。每筆以 `record_id` 對應三軸分類；此檔不進入 prepared 或標註檔。統計與按 Id 查詢使用 [`scope_inspect.py`](../../common/scope_inspect.py)。

## 定向生成與盲測重標流程

生成與標註拆為獨立的兩階段，不壓制自然共現的副標籤：

1. **產生藍圖**：

   ```bash
   uv run python -m data.sources.synthetic_short_text_zh.short_text.blueprint
   ```

2. **定向生成（寫入 `raw/batches/batch_XX.jsonl`）**：
   依藍圖指定的 `seed_label`、`scope`、`length_tier` 與 `style` 撰寫繁中短文本。生成時以自然語感為優先，允許句子自然帶出其他共現情緒或立場線索。
3. **提取並準備標準語料**：

   ```bash
   uv run python -m data.sources.synthetic_short_text_zh.short_text.extract
   uv run python -m data.sources.synthetic_short_text_zh.prepare --task short_text
   ```

4. **盲測重標（寫入 `raw/blind_annotations/part_XX.jsonl`）**：
   標註前先與使用者確認分類版本、`labeler.model` 與 `labeler.reasoning`，再使用[共用待標註清單工具](../../README.md#待標註清單)選取本批。標註者只讀本批 prepared 文字與指定分類定義，不看 `seed_label`。批次統一使用[正式決策格式](../../README.md#短文本情緒標註決策)，完整保留標註時的 `text`、`source`、`taxonomy_version` 與標註結果，不提供精簡格式或自行補入缺漏欄位。
5. **逐批匯入與對照驗收**：

   ```bash
   uv run python -m data.common.annotation_decisions synthetic_short_text_zh \
     data/sources/synthetic_short_text_zh/raw/blind_annotations/<batch>.jsonl --taxonomy-version fine
   uv run python -m data.common.annotation_inspect synthetic_short_text_zh
   uv run python -m data.sources.synthetic_short_text_zh.short_text.verify
   ```

   使用[共用保存入口](../../README.md#批次保存與唯讀驗收)逐批匯入。重標或人工確認時指定 `--revise`／`--confirm` 與 `--change-reason`，不得以目前 prepared 文字補造過去批次缺少的原文。

   `verify.py` 使用共用驗收與歷史選取函式，另外檢查原始生成文字並報告種子標籤命中率、標籤與長度分布。它不讀取盲測分檔、不修改資料，種子命中率也不作為改寫正式答案的依據。

## 未來增量擴充方式

當需要為全體或特定標籤增加樣本時：

1. 執行 `uv run python -m data.sources.synthetic_short_text_zh.short_text.blueprint --add-per-label <N>`（或以 `--labels <id1,id2>` 指定特定標籤）。
2. `short_text/blueprint.py` 會自動掃描 `raw/batches/*.jsonl` 中已存在的紀錄：
   - 將已生成資料與尚未完成的藍圖都納入 ID 保留範圍，從全域最大流水號 + 1 接續編號。
   - 統計各標籤目前已涵蓋的 `(T, G, length_tier, style)` 次數，優先挑選出現次數最少的組合。
   - 在新藍圖附上該標籤已生成的既有文本清單（`existing_texts`），供生成時比對，避免重複文字或雷同情境。
3. 完成新批次的生成後，依序執行 `short_text/extract.py`、`short_text/prepare.py`。依[共用規範](../../README.md#待標註清單)找出未完成的紀錄，分批盲測標註、匯入，再執行唯讀驗收。
