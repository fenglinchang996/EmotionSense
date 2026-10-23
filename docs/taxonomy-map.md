# 情緒分類

**範圍**：說話者在文本及可得語境中表達的感受。方向使用 **Positive／Negative／Ambiguous**（正向／負向／模糊），表示標籤通常的情感傾向；同一筆短文本可有多種感受。Ambiguous 表示線索明確、但正負依語境而定；「中性」與資訊不足的「unknown／難以判斷」另列，不屬於這三種方向。分類是專案使用的概念分組，不表示每一類都是瞬時情緒。中英文名稱是標註用的工作對譯；兩種語言的日常用法未必一對一，界線以表中說明為準。

共 **23 個家族**。每列有一個代表細類，其他近義或較具體的細類並列。**◆** 表示 [GoEmotions](https://aclanthology.org/2020.acl-main.372/) 原有標籤；「核心」為 Ekman 六類加上輕蔑。五套系統原有詞彙的來源見[來源對照](taxonomy-survey.md)。

[JSONL 版](taxonomy.jsonl)供後續標註程式或 LLM 讀取：**每行一個獨立標籤**，含中英文名稱、正負向、定義、必要的區辨說明、標籤用途與來源；`auxiliary_kind` 補充輔助標籤的線索類型，`exclusive: true` 表示該標籤必須單獨使用。檔案不預設家族到訓練輸出的映射，強度也屬個別文本而非標籤的固定屬性。`sources` 空陣列表示本專案增補。下文標為「不列入分類」或「暫不單列」的詞不會出現在 JSONL 候選中。

**目前標註版本為 `v1`。** `taxonomy.jsonl` 固定作為目前版本的讀取路徑，不在檔名加版號；舊版在升版時封存。做法見文末[分類版本](#分類版本)。

| 方向 | 家族 | 代表細類 | 其他細類 | 意義與界線 |
| --- | --- | --- | --- | --- |
| Positive | **愉悅／雀躍**（核心） | ◆ joy／喜悅 | ◆ amusement／覺得有趣或好笑、◆ excitement／興奮；happiness／開心、高興、enjoyment／愉快、pleasure／愉悅、contentment／滿足 | 高興、享受或雀躍；amusement 偏被逗樂或被娛樂，不泛指所有愉快。 |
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
| Negative | **憤怒／煩躁**（核心） | ◆ anger／憤怒 | ◆ annoyance／煩躁 | 對阻礙、不公或冒犯生氣、不耐。 |
| Negative | **恐懼**（核心） | ◆ fear／恐懼 | — | 面對危險、威脅或損失而害怕。 |
| Negative | **緊張** | ◆ nervousness／緊張 | anxiety／焦慮 | 緊張偏當下的緊繃；焦慮偏擔心可能發生的不利結果，兩者可重疊，不必有明確危險。 |
| Negative | **厭惡**（核心） | ◆ disgust／厭惡 | — | 對對象噁心或強烈反感，不等於憎恨。 |
| Negative | **輕蔑**（增列核心） | contempt／輕蔑 | — | 看低、鄙視或不屑某人。 |
| Negative | **憎恨** | hate／憎恨 | — | 對特定對象有強烈敵意；可能伴隨厭惡，但不等同厭惡。 |
| Negative | **嫉妒／羨妒** | jealousy／嫉妒、吃醋 | envy／羨妒、眼紅 | 本分類中 jealousy 偏擔心重視的關係或關注被取代；envy 限比較他人優勢而感到不舒服。英文日常用法有重疊，單純羨慕未必屬負向。 |
| Negative | **後悔／自責** | ◆ remorse／懊悔 | regret／後悔、guilt／愧疚 | 因自己的行為或選擇而難受；regret 可只是希望沒那樣做，remorse 與 guilt 更涉及自責或過錯。 |
| Negative | **尷尬** | ◆ embarrassment／尷尬 | — | 因社交場面、失誤或被注視而不自在。 |
| Negative | **羞愧** | shame／羞愧 | — | 對自身行為、身分或形象作負面評價，不只是更強的尷尬。 |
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

## 來源 41 詞之外的處理

[來源對照](taxonomy-survey.md)的 41 詞是五套系統的原有名稱，不含上表的 neutral；下列增補也不改動其數量。細選詞不會自動增加家族數。對譯不精確處以本專案的標註意思為準。

| 詞彙 | 處理 | 對譯、放置與理由 |
| --- | --- | --- |
| happiness／開心、高興 | 增補細選詞 | 歸入 joy 家族；此處取當下開心，不泛指人生整體幸福，不另建家族。 |
| anxiety／焦慮 | 增補細選詞 | 此處指擔憂、不安的感受，不是臨床診斷；歸入 nervousness 家族。[GoEmotions](https://aclanthology.org/2020.acl-main.372.pdf)的 nervousness 定義也提到 anxiety。 |
| hopelessness／絕望 | 增補細選詞 | 指失去希望的感受；歸入悲觀家族，但比一般悲觀更強，可另與無助並列標註。 |
| wistfulness／惆悵 | 增補細選詞 | **近譯**：兩者都可有淡淡的傷感；英文 [wistfulness](https://dictionary.cambridge.org/dictionary/english/wistful)偏留戀過往或未得之物，中文[惆悵](https://dict.revised.moe.edu.tw/dictView.jsp?ID=122599)也可只指失意。歸入悲傷家族。 |
| jealousy／嫉妒、envy／羨妒 | 增補家族與細選詞 | **工作區分**：jealousy 偏關係受威脅，envy 限比較他人優勢而難受。jealousy 也見於 [EmpatheticDialogues](https://aclanthology.org/P19-1534/)；英文 [jealousy](https://dictionary.cambridge.org/dictionary/english/jealousy) 與 [envy](https://dictionary.cambridge.org/dictionary/english/envy) 的日常用法有重疊。中文「羨慕」未必負面。共用一個家族。 |
| helplessness／無助感 | 增補其他分類 | 主觀上覺得無力應對；不強行歸入悲傷或恐懼。 |
| upset／難受、心情不好 | 不列入分類 | 可指難過、擔心或生氣，無法穩定對應單一情緒家族；depression／憂鬱也不是同義詞。不因出現 upset 就標為中性。 |
| unknown／難以判斷（資訊不足） | 增補標註狀態 | 專指文字或語境不足，與資訊足夠但無明顯情緒的中性分開。 |
| 遺憾 | 暫不單列 | **無固定對譯**：為自己選擇惋惜偏 *regret*；期待落空偏 *disappointment*；「很遺憾通知您」可能只是禮貌措辭。依語境判斷，不固定映射。 |
| 羨慕 | 暫不單列 | **無固定對譯**：英文 *envy* 也可能只表示想擁有他人之物，但本分類的負向 envy 限帶不舒服的比較；單純欣賞或渴望則考慮 admiration 或 desire。不直接固定映射。 |

樂觀／悲觀兼有未來評估成分，憎恨也可能是較持續的情感態度；它們保留為獨立家族。尷尬與羞愧在 [GoEmotions 的 embarrassment 定義](https://aclanthology.org/2020.acl-main.372.pdf)中有重疊，本分類則分列。

## 分類版本

`taxonomy_version` 記錄一組情緒標註所依據的分類版本，不是來源文本或標註檔格式的版本。目前的 `taxonomy.jsonl` 對應 `v1`，暫不另存一份相同檔案。建立 `v2` 時，先將當時的 `taxonomy.jsonl` 原樣複製到 `docs/taxonomy-archive/v1.jsonl`，再修改 `taxonomy.jsonl` 作為目前版本。之後升版時比照辦理。舊版封存檔不再修改。

| 版本 | 分類檔 | 變更與回查範圍 |
| --- | --- | --- |
| `v1` | 目前為 `docs/taxonomy.jsonl`；升為 `v2` 時封存至 `docs/taxonomy-archive/v1.jsonl` | 首版；50 個候選標籤。 |

後續新增或移除標籤、修改會影響選標的定義或界線時，先封存舊版，再將目前分類升為下一版，並在上表記錄變更的標籤 ID、需回查的舊標籤或狀態。標籤 ID 不改作另一個意思；若原概念被拆分或取代，建立新 ID 並記錄舊 ID 的處理方式。純錯字或來源連結修訂不使既有標註自動失效。

已人工確認的舊標註仍保留原 `taxonomy_version` 與 `verified`，不直接宣稱符合新版。新增標籤也可能影響舊的 `neutral` 或相近標籤；需依版本變更列出候選記錄，再人工複核。建立新版訓練資料時，只納入已依新版確認，或有明確相容規則的舊版記錄。
