# 情緒分類

**範圍**：說話者在文本及可得語境中表達的感受。方向使用 **Positive／Negative／Ambiguous**（正向／負向／模糊），表示標籤通常的情感傾向；同一筆短文本可有多種感受。Ambiguous 表示線索明確、但正負依語境而定；「中性」與資訊不足的「unknown／難以判斷」另列，不屬於這三種方向。分類是專案使用的概念分組，不表示每一類都是瞬時情緒。中英文名稱是標註用的工作對譯；兩種語言的日常用法未必一對一，界線以表中說明為準。

共 **23 個家族**。每列有一個代表細類，其他近義或較具體的細類並列。**◆** 表示 [GoEmotions](https://aclanthology.org/2020.acl-main.372/) 原有標籤；「核心」為 Ekman 六類加上輕蔑。七個來源系統的詞彙見[來源對照](taxonomy-survey.md)；來源中出現的詞不會自動加入本分類。

[JSONL 版](taxonomy.jsonl)供後續標註程式或 LLM 讀取：**每行一個獨立標籤**，含中英文名稱、正負向、定義、必要的區辨說明、標籤用途與來源；`auxiliary_kind` 補充輔助標籤的線索類型，`exclusive: true` 表示該標籤必須單獨使用。檔案不預設家族到訓練輸出的映射，強度也屬個別文本而非標籤的固定屬性。`sources` 記錄已確認的來源，不保證定義完全相同，也不保證列出[來源對照](taxonomy-survey.md)的每一個詞形對應；空陣列表示目前尚未記錄來源。

**目前工作版為 `v2`。** `taxonomy.jsonl` 供編修目前分類；已定稿的 `v1` 另存帶版號檔案，現有標註與檢查程式固定讀取 `v1` 的分類及映射。`v2` 標註流程與映射待建立。做法見文末[分類版本](#分類版本)。

| 方向 | 家族 | 代表細類 | 其他細類 | 意義與界線 |
| --- | --- | --- | --- | --- |
| Positive | **愉悅／雀躍**（核心） | ◆ joy／喜悅 | ◆ amusement／覺得有趣或好笑、◆ excitement／興奮；happiness／開心、高興、enjoyment／愉快、pleasure／愉悅、contentment／滿足 | 高興、享受或雀躍；happiness 指當下開心，不泛指人生幸福；amusement 偏被逗樂或被娛樂。 |
| Positive | **喜愛／愛** | ◆ love／愛、喜愛 | — | 對人、事物或理念有愛與情感依附，不限浪漫。 |
| Positive | **關懷** | ◆ caring／關懷 | compassion／同情、憐憫 | 關心他人福祉；compassion 特別涉及對方受苦。 |
| Positive | **欽佩** | ◆ admiration／欽佩 | — | 欣賞他人值得尊敬的特質或作為。 |
| Positive | **自豪** | ◆ pride／自豪 | — | 為自己或認同對象的成就感到驕傲。 |
| Positive | **感激** | ◆ gratitude／感激 | — | 因受惠於他人而感謝。 |
| Positive | **渴望** | ◆ desire／渴望 | — | 明確想得到某人、物或結果。 |
| Positive | **樂觀** | ◆ optimism／樂觀 | — | 對未來結果抱有希望或信心。 |
| Positive | **如釋重負** | ◆ relief／如釋重負 | — | 壓力、擔憂或威脅解除後的安心。 |
| Negative | **悲傷**（核心） | ◆ sadness／悲傷 | ◆ grief／悲痛；wistfulness／惆悵 | 難過或因失去而痛苦；grief 常涉及重大失去，惆悵偏淡淡的失意或留戀。 |
| Negative | **失望** | ◆ disappointment／失望 | — | 期待落空而失落或不滿，不必同時悲傷。 |
| Negative | **無聊** | boredom／無聊 | — | 想投入有意思或令人滿足的活動卻無法投入；僅評論「這部片很無聊」不等於說話者感到無聊。[研究](https://pubmed.ncbi.nlm.nih.gov/27709976/)支持與其他負向情緒區分。 |
| Negative | **憤怒／煩躁**（核心） | ◆ anger／憤怒 | ◆ annoyance／煩躁 | 對阻礙、不公或冒犯生氣、不耐。 |
| Negative | **恐懼**（核心） | ◆ fear／恐懼 | — | 面對危險、威脅或損失而害怕。 |
| Negative | **緊張** | ◆ nervousness／緊張 | anxiety／焦慮 | 緊張偏當下的緊繃；焦慮偏擔心可能發生的不利結果，不作臨床診斷。兩者可重疊；[GoEmotions](https://aclanthology.org/2020.acl-main.372.pdf) 的 nervousness 定義也包含 anxiety。 |
| Negative | **厭惡**（核心） | ◆ disgust／厭惡 | — | 對對象噁心或強烈反感，不等於憎恨。 |
| Negative | **輕蔑**（增列核心） | contempt／輕蔑 | — | 看低、鄙視或不屑某人。 |
| Negative | **憎恨** | hate／憎恨 | — | 對特定對象有強烈敵意；可能伴隨厭惡，但不等同厭惡。 |
| Negative | **嫉妒／羨妒** | jealousy／嫉妒、吃醋 | envy／羨妒、眼紅 | 本分類中 jealousy 偏擔心重視的關係或關注被取代；envy 限比較他人優勢而感到不舒服。英文日常用法有重疊，單純羨慕未必屬負向。 |
| Negative | **後悔／自責** | ◆ remorse／懊悔 | regret／後悔、guilt／愧疚 | 因自己的行為或選擇而難受；regret 可只是希望沒那樣做，remorse 與 guilt 更涉及自責或過錯。 |
| Negative | **尷尬／羞愧** | ◆ embarrassment／尷尬 | shame／羞愧 | 尷尬偏社交失誤或被注視時的不自在；羞愧偏對自身作負面評價。兩個標籤仍可分別標註，訓練時合併輸出為 embarrassment；[GoEmotions 定義](https://aclanthology.org/2020.acl-main.372.pdf)也涵蓋 shame。 |
| Negative | **悲觀** | pessimism／悲觀 | hopelessness／絕望 | 對未來結果抱有負面預期；絕望偏向認為重要的好結果已無望，常伴無助，但兩者不等同。 |
| Ambiguous | **驚訝**（核心） | ◆ surprise／驚訝 | — | 事情出乎預期；驚喜、驚恐可再與喜悅或恐懼並列。 |

## 其他分類

以下也是可標註的詞彙，包含立場、認知與處境感受等線索，不計入上方 23 個家族。

| 方向 | 類型 | 標籤 | 意義與界線 |
| --- | --- | --- | --- |
| Positive | 立場／評價 | ◆ approval／認同 | 對某人或事持肯定看法；不必同時喜悅。 |
| Negative | 立場／評價 | ◆ disapproval／不贊同（否定） | 對某人或事持負面評價；純事實否定不算。 |
| Negative | 處境感受 | helplessness／無助感 | 主觀上覺得無力改變或應對處境；可伴隨悲傷、恐懼或焦慮，不等同其中任何一種。 |
| Ambiguous | 接納 | acceptance／接納 | 接受某人、某事或現況；可能出於喜歡，也可能是不得不接受，不等於認同。 |
| Positive | 關係／信念 | trust／信任 | 相信對方可靠、願意信賴；不必同時喜愛。 |
| Ambiguous | 對未來的預期 | anticipation／預期、期待 | 留意尚未發生的結果；可能盼望，也可能擔心。 |
| Ambiguous | 認知線索 | ◆ curiosity／好奇 | 想知道或探索；未必感到愉快。 |
| Ambiguous | 認知線索 | ◆ confusion／困惑 | 不理解或不確定如何解讀；未必感到不滿。 |
| Ambiguous | 認知線索 | ◆ realization／恍然大悟 | 突然理解或意識到；得知的內容可好可壞。 |
| Positive | 認知線索 | interest／感興趣 | 對事物願意關注或了解；不必同時喜悅。 |
| — | 標註狀態 | ◆ neutral／中性 | 資訊足夠，但當前說話者沒有明顯表達上述情緒或線索；客觀描述他人的情緒仍可屬中性。 |
| — | 標註狀態 | unknown／難以判斷（資訊不足） | 文字或語境不足以判斷；與中性、Ambiguous 不同。 |

## 來源詞彙以外的處理

[來源對照](taxonomy-survey.md)收錄七套來源的 82 個對照詞彙。下表列出不在來源對照中的現有標籤，以及討論過但未採用的詞。`neutral` 是來源已有的標註狀態，未計入詞彙表；現有標籤的意義與界線以上表及 JSONL 為準。

| 詞彙 | 處理 | 補充 |
| --- | --- | --- |
| happiness／開心、高興 | 保留細標籤 | joy 家族。 |
| hopelessness／絕望 | 保留細標籤 | 悲觀家族。 |
| wistfulness／惆悵 | 保留細標籤 | [wistfulness](https://dictionary.cambridge.org/dictionary/english/wistful)偏留戀過往，[惆悵](https://dict.revised.moe.edu.tw/dictView.jsp?ID=122599)也可僅指失意，屬近譯。 |
| helplessness／無助感 | 保留輔助標籤 | 列於其他分類。 |
| unknown／難以判斷 | 保留標註狀態 | — |
| upset／難受、心情不好 | 不列入 | 可指多種情緒，亦不等於 depression／憂鬱；不因無此標籤就選中性。 |
| 遺憾 | 不單列 | 為自己選擇惋惜偏 regret，期待落空偏 disappointment；「很遺憾通知您」可能只是禮貌措辭。 |
| 羨慕 | 不單列 | 本分類的負向 envy 限帶不舒服的比較；單純欣賞或渴望可考慮 admiration 或 desire。 |

## 分類版本

`taxonomy_version` 記錄一組情緒標註所依據的分類版本，不是來源文本或標註檔格式的版本。已定稿的分類使用帶版本名稱的檔案，讓程式固定讀取所需版本；Git 保留修改歷史。目前 `taxonomy.jsonl` 是本專案的 `v2` 工作檔，定稿時原樣另存為 `taxonomy-v2.jsonl`。定稿後不改標籤 ID、意義或界線；不影響選標的來源資訊可補正。

| 版本 | 分類檔 | 變更與回查範圍 |
| --- | --- | --- |
| `v1` | `taxonomy/taxonomy-v1.jsonl` | 已定稿；50 個候選標籤。現有映射為 `taxonomy/taxonomy-v1-mapping-v1.json`，將 `shame` 與 `embarrassment` 合併輸出；原始標註不變。 |
| `v2` | `taxonomy/taxonomy.jsonl`（工作檔） | 新增 `boredom` 獨立家族；23 個家族、51 個候選標籤。舊標註優先回查 `neutral`、`annoyance`、`disapproval` 及其他有無聊感受線索的記錄，不自動轉換。 |
| `go` | `taxonomy/taxonomy-go.jsonl` | 依 [GoEmotions 官方標籤順序](https://raw.githubusercontent.com/google-research/google-research/master/goemotions/data/emotions.txt)列出 27 類加 `neutral`；方向取自[官方對照](https://raw.githubusercontent.com/google-research/google-research/master/goemotions/data/sentiment_mapping.json)，繁中定義譯自[論文附錄 A](https://aclanthology.org/2020.acl-main.372.pdf)。`unknown` 不屬原分類。 |

`go` 的中文名稱沿用本專案譯名。GoEmotions 的 `neutral` 用於無法確定文本表達任何列出情緒的情況；本專案 `v1`／`v2` 另將資訊不足列為 `unknown`，兩者不直接互換。

V1→Go 的[映射檔](taxonomy-v1-mapping-go.json)維持 Go 的 28 個輸出類別。無可靠對應的 V1 標籤列在 unmapped_sources；建立 Go 訓練資料時，含有任一未對應標籤的整筆資料須排除，不轉成 neutral 或 unknown。這不改動原始 V1 標註。

後續新增或移除標籤、修改會影響選標的定義或界線時，在 `taxonomy.jsonl` 編修下一版；定稿後另存帶版號檔案，並在上表記錄變更的標籤 ID、需回查的舊標籤或狀態。標籤 ID 不改作另一個意思；若原概念被拆分或取代，建立新 ID 並記錄舊 ID 的處理方式。純錯字或 `sources` 補正不使既有標註自動失效。

已人工確認的舊標註仍保留原 `taxonomy_version` 與 `verified`，不直接宣稱符合新版。新增標籤也可能影響舊的 `neutral` 或相近標籤；需依版本變更列出候選記錄，再人工複核。建立新版訓練資料時，只納入已依新版確認，或有明確相容規則的舊版記錄。
