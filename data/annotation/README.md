# 標註與整合

本文件負責共用標註與整合流程（涵蓋短文本、長文本與對話）。來源取得與清洗見各來源 README；輸入與輸出契約見[共用序列格式](../sequence-format.md)。

先由來源的準備流程產出 `data/sources/<dataset>/prepared.jsonl`。下方指令的 `<dataset>` 是來源目錄名稱，例如 `goemotions` 或 `dailydialog`；所有指令都在專案根目錄執行。

需要 LLM 標註時，先建立 run 並完成至少一批，再整合正式標註。只使用來源標籤時，可直接執行[純來源整合](#整合正式標註)。

## LLM 標註

標註提示使用各標籤的核心定義（`definition_zh`）與[共用標註原則](../../taxonomy/annotation-rules.md)，並保留 `id`、`zh`、`label_kind` 與 `exclusive` 等識別及互斥資訊。`boundary_zh` 不傳入提示，留在分類文件中供檢視案例時參考。每個 run 的 `taxonomy.json` 仍保存完整分類，實際送給 LLM 的內容以各批次的 `prompt.txt` 為準。

標註原則分為共用規則與各資料結構的專屬檔案。建立提示時，依該批紀錄的 `kind` 選取適用檔案，連同共用規則送入模型；run 內保存這四份規則檔案。

各資料結構的專屬原則見[文章](../../taxonomy/annotation-rules-article.md)、[對話](../../taxonomy/annotation-rules-dialogue.md)與[句子（短文本）](../../taxonomy/annotation-rules-short-text.md)。

先確認本機可以使用已登入的 `codex` CLI，並將 `<run_name>` 換成新的 run 名稱。在專案根目錄執行：

```bash
uv run -m data.annotation.annotate start <dataset> <run_name>
```

`start` 保存本次設定、taxonomy、標註原則與輸入，依 prepared 順序分批並執行標註。預設每批 20 筆完整 record，runner 為 `codex`、模型為 `gpt-6.2-sol`、reasoning 為 `medium`、taxonomy 為 `fine`。批次大小、runner、模型、reasoning 和 taxonomy 在建立 run 時選定，例如加上 `--batch-size 50` 改為每批 50 筆；完整參數見 `start --help`。

執行中斷或分次處理時，沿用同一個 run 續跑：

```bash
uv run -m data.annotation.annotate resume <dataset> <run_name>
```

`resume` 沿用該 run 保存的設定、輸入與 prompt，跳過已有 `candidate.jsonl` 的批次。失敗的批次由下次續跑重新執行。同一 run 一次只啟動一個程序；需要平行處理時，使用 `--workers` 指定同時執行的批次數，預設為 1。`start` 與 `resume` 都可加上 `--max-batches` 限制本次新執行的批數，省略時處理全部剩餘批次。

若想先檢查一批結果，可用以下範例建立 run，只執行第一批：

```bash
uv run -m data.annotation.annotate start <dataset> smoke-20 --max-batches 1
```

完成的候選存於來源目錄下的 `annotation_runs/<run_name>/<batch>/candidate.jsonl`。上述範例的第一批位於 `smoke-20/batch_0001/`。每行是一筆完整 record，可抽看 `units` 內的 `llm_labels` 和 `llm_evidence`；其餘欄位見[序列格式](../sequence-format.md#llm-候選標註)。若沒有候選檔，可在同一批目錄查看 `events.jsonl`、`stderr.log` 與 CLI 已產生的 `response.json`。

確認結果後，使用 `resume <dataset> smoke-20` 繼續該 run；若仍想每次只跑一批，可加上 `--max-batches 1`。

`annotate` 到 LLM 候選為止，不讀取來源標籤映射。已有批次完成後，可依下一節將選定 run 整合為 `annotations.jsonl`。

## 跨資料集的審閱參考

以下整理已完成的 DailyDialog 實驗經驗，供新來源驗收與複核使用。標籤範圍仍以[正式定義](../../taxonomy/taxonomy-fine.md)為準，研究來源與合併取捨見[分類設計](../../taxonomy/taxonomy-fine-discussion.md)。實驗數字與完整案例集中在 [DailyDialog 審閱索引](../sources/dailydialog/README.md#標註審閱與保存)。

- **先確認比較的是同一批內容。** 沿用輸入時核對 prepared 雜湊，再按 dataset、record_id、發言位置比對原文、順序與 speaker_id。純 LLM 比較只用候選的 `llm_labels`，與整合結果、來源標籤分開。
- **以實際快照解釋變動。** 核心定義、規則、提示內容與模型設定都可能影響結果。「較強的」等程度詞可能連平淡但明確的感受一起壓低；跨版本差異不能單獨證明改字的因果，也不是同提示重跑的穩定度測量。
- **數量與換標一起看。** 同時列數量、占全部發言比例、新增、移除與重疊。淨差小仍可能有大量增減抵銷；小樣本的高百分比要連同實際筆數解讀。分類合併按同一發言取舊標籤聯集，移除分類不算模型漏判。
- **抽查涵蓋新增、移除及保留對照。** 閱讀完整語境、說話者、兩輪標籤與理由，區分合理變化、可接受歧義、可能漏判／過度判讀、明確歸屬或結構錯誤。不要只靠情緒詞或理由中的單一用語判錯。
- **複核保留有效更正。** 獨立審閱者先形成自己的判斷，再核對既有結論；將改判及理由放回案例或明確連結更正，避免後人只讀到早期較武斷的結論。
- **用新來源的內容決定補查範圍。** 已接受的相近標籤歧義不必反覆改定義。優先看新型的說話者歸屬錯誤、穩定偏離定義，或相較既有基準明顯惡化的類別。下游訓練改善可作採用依據，但不單獨證明標註更穩定。

| 新來源可優先檢查的情境 | 審閱重點 |
|---|---|
| 提問、探索、一般事務互動 | curiosity／interest 是否符合自身定義，而非把問句或任務需求一律當作感受。 |
| 道謝、邀約、求助、提供協助 | 謝意、渴求與關懷是否有語境支持；接受禮貌互動可能同時傳達感受。 |
| 自信、自我評價、他人處境 | confidence 是否落在自身能力／表現／特質；helplessness 等是否誤把他人處境算到說話者。 |
| 合併類別與相近感受 | jealousy 的羨妒、embarrassment 的羞愧是否仍有涵蓋。合併後的少量漏判與相近標籤取捨，不等於整個分支遺失。 |
| 回憶、久別、思念 | nostalgia 是否有珍視或留戀過往的內容，而非僅提到過去或想念某人。 |

## 整合正式標註

在專案根目錄選擇一種模式執行：

```bash
# 純來源：預設使用 fine，也可透過 --taxonomy-version 選擇其他分類
uv run -m data.annotation.integrate <dataset> --source-only

# LLM 與來源合併：使用指定 run 的已完成批次
uv run -m data.annotation.integrate <dataset> --run <run_name>

# 只使用 LLM 標籤
uv run -m data.annotation.integrate <dataset> --run <run_name> --llm-only
```

以上方式由 [integrate.py](integrate.py) 寫入來源的 `annotations.jsonl`，替換既有正式標註。LLM 模式整合已有候選檔的批次，至少需要一批；尚未完成的批次會跳過。再次執行會以當時所有已完成批次覆寫同一份檔案。LLM 模式可加上 `--taxonomy-version` 核對 run 的版本名稱。來源 mapping、標籤合併、分類相容性與輸出驗收規則集中於[序列格式](../sequence-format.md#annotationsjsonl)。
