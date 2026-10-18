# 情緒分類

**範圍**：說話者在文本及可得語境中表達的感受。方向使用 **Positive／Negative／Ambiguous**（正向／負向／模糊），表示標籤通常的情感傾向；同一句可有多種感受。Ambiguous 表示線索明確、但正負依語境而定；「中性」與資訊不足的「難以判斷」另列，不屬於這三種方向。分類是專案使用的概念分組，不表示每一類都是瞬時情緒。

共 **23 個家族**。每列有一個代表細類，其他近義或較具體的細類並列。**◆** 表示 [GoEmotions](https://aclanthology.org/2020.acl-main.372/) 原有標籤；「核心」為 Ekman 六類加上輕蔑。五套系統原有詞彙的來源見[來源對照](taxonomy-survey.md)。

| 方向 | 家族 | 代表細類 | 其他細類 | 意義與界線 |
| --- | --- | --- | --- | --- |
| Positive | **愉悅／雀躍**（核心） | ◆ joy／喜悅 | ◆ amusement／覺得有趣或好笑、◆ excitement／興奮；enjoyment／愉快、pleasure／愉悅、contentment／滿足 | 高興、享受或雀躍；amusement 偏被逗樂或被娛樂，不泛指所有愉快。 |
| Positive | **喜愛／愛** | ◆ love／愛、喜愛 | — | 對人、事物或理念有愛與情感依附，不限浪漫。 |
| Positive | **關懷** | ◆ caring／關懷 | compassion／同情、憐憫 | 關心他人福祉；compassion 特別涉及對方受苦。 |
| Positive | **欽佩** | ◆ admiration／欽佩 | — | 欣賞他人值得尊敬的特質或作為。 |
| Positive | **自豪** | ◆ pride／自豪 | — | 為自己或認同對象的成就感到驕傲。 |
| Positive | **感激** | ◆ gratitude／感激 | — | 因受惠於他人而感謝。 |
| Positive | **渴望** | ◆ desire／渴望 | — | 明確想得到某人、物或結果。 |
| Positive | **樂觀** | ◆ optimism／樂觀 | — | 對未來結果抱有希望或信心。 |
| Positive | **如釋重負** | ◆ relief／如釋重負 | — | 壓力、擔憂或威脅解除後的安心。 |
| Negative | **悲傷**（核心） | ◆ sadness／悲傷 | ◆ grief／悲痛 | 難過或因失去而痛苦；grief 常涉及重大失去。 |
| Negative | **失望** | ◆ disappointment／失望 | — | 期待落空而失落或不滿，不必同時悲傷。 |
| Negative | **憤怒／煩躁**（核心） | ◆ anger／憤怒 | ◆ annoyance／煩躁 | 對阻礙、不公或冒犯生氣、不耐。 |
| Negative | **恐懼**（核心） | ◆ fear／恐懼 | — | 面對危險、威脅或損失而害怕。 |
| Negative | **緊張** | ◆ nervousness／緊張 | anxiety／焦慮 | 緊張偏當下的緊繃；焦慮偏擔心可能發生的不利結果，兩者可重疊，不必有明確危險。 |
| Negative | **厭惡**（核心） | ◆ disgust／厭惡 | — | 對對象噁心或強烈反感，不等於憎恨。 |
| Negative | **輕蔑**（增列核心） | contempt／輕蔑 | — | 看低、鄙視或不屑某人。 |
| Negative | **憎恨** | hate／憎恨 | — | 對特定對象有強烈敵意；可能伴隨厭惡，但不等同厭惡。 |
| Negative | **嫉妒／羨妒** | jealousy／嫉妒、吃醋 | envy／羨妒、眼紅 | jealousy 偏擔心重視的關係或關注被他人取代；envy 偏在意他人擁有自己想要的優勢。兩者可並存，也可另標憤怒、恐懼或悲傷。 |
| Negative | **後悔／自責** | regret／後悔 | ◆ remorse／懊悔、guilt／愧疚 | 因自己的行為或選擇而難受；後兩者較涉及責任或過錯。 |
| Negative | **尷尬** | ◆ embarrassment／尷尬 | — | 因社交場面、失誤或被注視而不自在。 |
| Negative | **羞愧** | shame／羞愧 | — | 對自身行為、身分或形象作負面評價，不只是更強的尷尬。 |
| Negative | **悲觀** | pessimism／悲觀 | — | 對未來結果抱有負面預期，不必同時悲傷或恐懼。 |
| Ambiguous | **驚訝**（核心） | ◆ surprise／驚訝 | — | 事情出乎預期；驚喜、驚恐可再與喜悅或恐懼並列。 |

## 其他分類

以下也是可標註的詞彙，主要描述立場、關係或認知線索，不計入上方 23 個家族。

| 方向 | 類型 | 標籤 | 意義與界線 |
| --- | --- | --- | --- |
| Positive | 立場／評價 | ◆ approval／認同 | 對某人或事持肯定看法；不必同時喜悅。 |
| Negative | 立場／評價 | ◆ disapproval／不贊同（否定） | 對某人或事持負面評價；純事實否定不算。 |
| Ambiguous | 接納 | acceptance／接納 | 接受某人、某事或現況；可能出於喜歡，也可能是不得不接受，不等於認同。 |
| Positive | 關係／信念 | trust／信任 | 相信對方可靠、願意信賴；不必同時喜愛。 |
| Ambiguous | 對未來的預期 | anticipation／預期、期待 | 留意尚未發生的結果；可能盼望，也可能擔心。 |
| Ambiguous | 認知線索 | ◆ curiosity／好奇 | 想知道或探索；未必感到愉快。 |
| Ambiguous | 認知線索 | ◆ confusion／困惑 | 不理解或不確定如何解讀；未必感到不滿。 |
| Ambiguous | 認知線索 | ◆ realization／恍然大悟 | 突然理解或意識到；得知的內容可好可壞。 |
| Positive | 認知線索 | interest／感興趣 | 對事物願意關注或了解；不必同時喜悅。 |
| — | 標註狀態 | ◆ neutral／中性 | 資訊足夠，但沒有明顯表達上述情緒或線索。 |
| — | 標註狀態 | 難以判斷／資訊不足 | 文字或語境不足以判斷；與中性、Ambiguous 不同。 |

樂觀／悲觀兼有未來評估成分，憎恨也可能是較持續的情感態度；它們保留為獨立家族。尷尬與羞愧在 [GoEmotions 的 embarrassment 定義](https://aclanthology.org/2020.acl-main.372.pdf)中有重疊，本分類則分列。

anxiety 是本分類增補的細類；[GoEmotions](https://aclanthology.org/2020.acl-main.372.pdf)將它放在 nervousness 的定義中。jealousy 見 [EmpatheticDialogues](https://aclanthology.org/P19-1534.pdf)；jealousy 與 envy 的界線參考[相關研究](https://journals.sagepub.com/doi/abs/10.1177/0146167294206008)。這三詞不計入來源對照的 41 個名稱。
