# Fine 分類定義

本文件負責 fine 標籤的定義、判讀界線與詞彙取捨。訓練輸出的合併與排除規則見[訓練映射](taxonomy-map.md#訓練映射)，詞彙來源見[來源對照](taxonomy-survey.md)。

## 分組與閱讀方式

目前 fine 共 **58 個可選標籤**，依主要性質分為下列六組。分組供閱讀與解釋使用，不表示心理概念互斥，也不決定訓練時如何合併。

| 分組 | 識別名稱 | 數量 | 說明 |
| --- | --- | ---: | --- |
| [情緒感受](#情緒感受) | `emotion` | 32 | 文字表達的主觀感受或情緒反應。 |
| [對象情感](#對象情感) | `relational` | 8 | 對人、事物或理念的依附、關切、敬重或敵意。 |
| [評價與處境判斷](#評價與處境判斷) | `appraisal` | 8 | 對價值、可靠性、能力、未來結果或可控制性的判斷。 |
| [動機與投入](#動機與投入) | `motivation` | 5 | 對取得結果、探索或投入活動的欲求與意願。 |
| [認知狀態](#認知狀態) | `cognitive` | 3 | 理解、存疑或理解上的變化。 |
| [標註狀態](#標註狀態) | `status` | 2 | 資訊是否足夠，以及是否有可辨識的情緒或其他線索。 |

[JSONL](taxonomy-fine.jsonl) 的必填欄位 `label_kind` 使用上表六種識別名稱，與文件分組一致。JSONL 每行是一個標籤，供程式與標註流程讀取，下表逐項呈現其定義與界線。

分組不代表持續時間。「一直很悲傷」仍是情緒感受，「這次我相信你」仍是對可靠性的判斷。不同分組可有各自線索而並列；同組也不表示應合併標籤。

## 標註原則

- 只判斷當前說話者或敘述者在文本及可得語境中表達的感受或線索，不補造背景、動機或內心感受。提到他人的情緒、使用禮貌用語或敘述情緒事件，不直接代表說話者有相同感受。
- 引述或角色台詞若有獨立標註單位，以該角色為表達者；若與敘述混在同一單位，不把被引述者的情緒算到敘述者身上。
- 每個標籤都需有可辨識的表達線索。不因選了具體細類就自動補選較寬的標籤；有各自線索時可複選。
- 不另標情緒強度。難以穩定區分的近義詞或單純強度差異不另設標籤，見[未收錄詞彙](#不收錄為標籤的來源詞)。
- `exclusive: true` 表示必須單獨使用。`neutral` 的判斷涵蓋整套分類，不只是情緒感受組；資訊不足依 `unknown` 的界線處理。
- 無法從現有文字穩定判斷字面情緒或反諷時，依 `unknown` 處理，不強迫選字面情緒或視為 `neutral`，也不因句子短就選 `unknown`。例如「太好了，又要加班了」須依可得語境判斷。
- 中英文名稱是工作對譯，日常用法未必一對一，選標依定義與界線。

方向使用 Positive／Negative／Ambiguous，表示標籤通常的情感傾向。Ambiguous 表示線索明確，但正負依語境而定；標註狀態不屬於這三種方向。

**◆** 表示 GoEmotions 原有標籤，**★** 表示 JSONL 的 `core: true`（Ekman 六類加上輕蔑）。`sources` 記錄已確認的來源，不保證定義完全相同或涵蓋來源的每個詞形；空陣列表示尚未記錄來源。

## 情緒感受

### 感受與反應

| 標籤 | 中文名稱 | 方向 | 定義 | 判讀界線 |
| --- | --- | --- | --- | --- |
| ◆ ★ `joy` | 喜悅 | Positive | 高興、快樂。 | 涵蓋一般開心、愉快與享受；興奮、被逗樂或知足有明確線索時，可選更具體的標籤。不因選了 amusement 或 excitement 就自動補選 joy；只有另有喜悅線索時才並列。 |
| ◆ `amusement` | 覺得有趣或好笑 | Positive | 覺得好玩、被逗樂或被娛樂。 | 偏被逗樂或被娛樂，不泛指所有愉快。 |
| ◆ `excitement` | 興奮 | Positive | 熱切、雀躍或激動。 | — |
| `contentment` | 滿足 | Positive | 安穩、知足的正向感受。 | 偏安穩知足的感受；satisfaction 更偏對結果符合期待而滿意。僅對結果作正面評價可選 approval。 |
| `satisfaction` | 滿意 | Positive | 因結果或現況符合期待而感到滿意。 | 偏說話者的滿意感受；若只是判斷事物很好而無感受線索，可選 approval。可與 contentment 並列，但不因近義就同時選。 |
| ◆ `relief` | 如釋重負 | Positive | 壓力解除後安心。 | 需有壓力、擔憂或威脅解除的線索。 |
| ◆ ★ `sadness` | 悲傷 | Negative | 難過、哀傷。 | 期待落空但不明顯難過時可選 disappointment。 |
| ◆ `grief` | 悲痛 | Negative | 重大失去後的深切悲傷。 | 須有重大失去或喪失的語境線索；單純悲傷程度強烈仍選 sadness，也不因某人去世的客觀敘述直接推定說話者悲痛。 |
| ◆ `disappointment` | 失望 | Negative | 期待落空後失落或不滿。 | 不必同時悲傷。 |
| `loneliness` | 孤獨感 | Negative | 感到自己想要的人際連結不足而孤單。 | 是主觀的孤獨感，不等於客觀獨處，也不必同時悲傷。 |
| `boredom` | 無聊 | Negative | 想投入有意思或令人滿足的活動，卻無法投入而感到無聊。 | 須有當前說話者的無聊感受線索；單純說某事物無聊是評價，不必然表達 boredom。不同於悲傷或因受阻而生氣的煩躁。 |
| ◆ ★ `anger` | 憤怒 | Negative | 生氣、對阻礙或冒犯不滿。 | 偏對阻礙、不公或冒犯生氣，常帶責備或抗議；不只以強度和 annoyance 區分。 |
| ◆ `annoyance` | 煩躁 | Negative | 因受打擾、反覆不順或瑣事而感到不耐或被惹煩。 | 未必認為對方有過錯；不只以較輕的怒氣定義，也不只因事物麻煩就推定說話者煩躁。 |
| ◆ ★ `disgust` | 厭惡 | Negative | 噁心或強烈反感。 | 強烈反感或噁心，不等於對對象懷有敵意的 hate。 |
| ◆ ★ `fear` | 恐懼 | Negative | 面對威脅或損失而害怕。 | 需有說話者面對威脅或損失而害怕的線索；不能只因事件可怕就推定恐懼。遭遇駭人事物而震駭可選 horror，單純緊繃可選 nervousness。 |
| `horror` | 驚駭 | Negative | 遭遇駭人、令人毛骨悚然的事物而感到驚駭。 | 偏遭遇駭人事物而震駭，不只表示恐懼程度更強；單純非常害怕選 fear。若也有出乎預期或噁心線索，可另選 surprise 或 disgust。單純評論作品恐怖不等於說話者驚駭。 |
| ◆ `nervousness` | 緊張 | Negative | 當下感到緊繃或不安，不必涉及明確危險。 | 偏當下緊繃；對未來不利結果的擔憂偏 anxiety。兩者有各自線索時可並列。 |
| `anxiety` | 焦慮 | Negative | 擔憂可能發生的不利結果而不安；不作臨床診斷。 | 偏對未來不利結果的擔憂，包含忐忑不安；與當下緊繃的 nervousness 可重疊，不作臨床診斷。 |

### 成就、關係與回顧感受

| 標籤 | 中文名稱 | 方向 | 定義 | 判讀界線 |
| --- | --- | --- | --- | --- |
| ◆ `pride` | 自豪 | Positive | 因自己或認同對象的成就而驕傲。 | 對自己或認同對象的成就；達成或戰勝後的勝利感可選 triumph。對他人值得尊敬的特質偏 admiration。 |
| `triumph` | 勝利感 | Positive | 達成目標或克服阻礙後感到勝利。 | 偏達成目標或戰勝阻礙後的勝利感；一般對成就感到驕傲選 pride。若同時明確高興，可並列 joy；單純敘述獲勝不必推定有勝利感。 |
| ◆ `gratitude` | 感激 | Positive | 因受惠而感謝。 | 對他人的幫助、分享或善意表達謝意可選；純公文結尾、無特定受惠內容的客套套語或反諷道謝不自動選。 |
| `jealousy` | 嫉妒、吃醋 | Negative | 擔心重視的關係或關注被他人取代。 | 本分類偏關係或關注受威脅；日常英文可與 envy 重疊。 |
| `envy` | 羨妒、眼紅 | Negative | 比較他人優勢而感到不舒服。 | 本分類限帶不舒服的比較；單純羨慕、欣賞或想要不算。 |
| ◆ `remorse` | 懊悔 | Negative | 後悔且感到自責或有過錯。 | 比 regret 更涉及自責或過錯。 |
| `regret` | 後悔 | Negative | 希望自己先前沒有那樣選擇或行動。 | 可只是希望沒那樣做，不必有過錯或自責。 |
| `guilt` | 愧疚 | Negative | 因認為自己做錯或未盡責而難受。 | 偏認為自己傷害他人或違反責任；只想改變選擇而未涉及過錯，可選 regret。 |
| ◆ `embarrassment` | 尷尬 | Negative | 因社交失誤、被注視或難為情而不自在。 | 偏社交失誤、被注視或難為情；僅是社交彆扭可選 awkwardness，對自身整體作負面評價可選 shame。 |
| `awkwardness` | 不自在 | Negative | 在社交情境中感到彆扭、不自然。 | 不一定涉及社交失誤、丟臉或對自身作負面評價；可與 embarrassment 重疊。 |
| `shame` | 羞愧 | Negative | 對自身作負面評價；不只是尷尬較強。 | 偏因未達自己重要標準而對自身作負面評價；公開社交失誤偏 embarrassment。 |
| ◆ ★ `surprise` | 驚訝 | Ambiguous | 事情出乎預期，本身不定正負。 | 本身不定正負；驚喜或驚恐可再與 joy 或 fear 並列。 |
| `awe` | 敬畏、震撼 | Ambiguous | 面對宏大或超出原有理解的事物而感到敬畏、震撼；可正可負。 | 不要求出乎預期，也不必欽佩某人；可與 surprise、admiration 或 fear 並列，但不固定映射成其中任何組合。 |
| `nostalgia` | 懷舊 | Ambiguous | 回想曾珍視的過去而感到留戀，可能兼有溫暖與失落。 | 單純提及過去不算；若明顯悲傷、喜悅或孤獨，可並列相應標籤，不固定映射成 sadness。 |

## 對象情感

| 標籤 | 中文名稱 | 方向 | 定義 | 判讀界線 |
| --- | --- | --- | --- | --- |
| ◆ `love` | 愛、喜愛 | Positive | 對人、事物或理念有愛與情感依附，不限浪漫。 | — |
| `adoration` | 崇愛 | Positive | 對人、事物或理念懷有崇敬或理想化的喜愛。 | 須有喜愛或情感依附，以及崇敬或理想化的線索；僅因喜愛強烈不選。只有欽佩而無愛或依附時，可選 admiration。 |
| `romance` | 浪漫情愛 | Positive | 與戀愛中的親密或愛慕有關的情感。 | 限戀愛中的親密或愛慕；一般喜愛或非戀愛依附選 love。不把單純渴望或性吸引直接推定為戀愛，可另標 desire。 |
| ◆ `caring` | 關懷 | Positive | 關心他人福祉。 | 關心他人福祉；對方受苦時的體恤可選 compassion。 |
| `compassion` | 同情、憐憫 | Positive | 體恤他人痛苦。 | 特別涉及對方受苦，不等於一般關心。 |
| ◆ `admiration` | 欽佩 | Positive | 覺得他人值得尊敬。 | 欣賞他人；為自己或認同對象的成就驕傲可選 pride。 |
| ★ `contempt` | 輕蔑 | Negative | 看低、鄙視或不屑某人。 | 看低或不屑某人，不等於單純不贊同某事。 |
| `hate` | 憎恨 | Negative | 對特定對象有強烈敵意，可能伴隨厭惡。 | 可能伴隨厭惡，但不等同 disgust。 |

## 評價與處境判斷

| 標籤 | 中文名稱 | 方向 | 定義 | 判讀界線 |
| --- | --- | --- | --- | --- |
| ◆ `approval` | 認同 | Positive | 對某人或事持肯定看法；不必同時喜悅。 | 肯定評價不必伴隨滿意感；若說話者確實因結果符合期待而感到滿意，可另選 satisfaction。 |
| ◆ `disapproval` | 不贊同（否定） | Negative | 對某人或事持負面評價；純事實否定不算。 | — |
| `trust` | 信任 | Positive | 相信對方可靠、願意信賴；不必同時喜愛。 | — |
| `confidence` | 自信 | Positive | 相信自己有能力或判斷力應對或完成某事。 | 不同於對未來結果普遍樂觀的 optimism，也不必已有成就而感到 pride。 |
| ◆ `optimism` | 樂觀 | Positive | 預期未來會有好結果，或對此有信心。 | 偏相信好結果會發生；若只是期盼仍有可能、信心不高，可選 hope。 |
| `pessimism` | 悲觀 | Negative | 對未來抱有負面預期。 | 一般負面預期；hopelessness 更接近認為好結果已無望。 |
| `hopelessness` | 絕望 | Negative | 認為重要的好結果已無望，常伴無助，但兩者不等同。 | 不等同無助感；可同時標 helplessness。 |
| `helplessness` | 無助感 | Negative | 主觀上覺得無力改變或應對處境；可伴隨悲傷、恐懼或焦慮，不等同其中任何一種。 | — |

## 動機與投入

| 標籤 | 中文名稱 | 方向 | 定義 | 判讀界線 |
| --- | --- | --- | --- | --- |
| ◆ `desire` | 渴望 | Positive | 想得到某人、物或結果。 | 需有說話者想得到某人、物或結果的表達；單純使用「想」字作思考或陳述計畫不算，也不自動並列 joy 或 love。 |
| `hope` | 希望 | Positive | 期盼想要的結果仍有可能實現。 | 不必相信結果很可能成功；optimism 更偏向對未來有利結果的預期或信心。 |
| ◆ `curiosity` | 好奇 | Ambiguous | 想知道或探索；未必感到愉快。 | — |
| `interest` | 感興趣 | Positive | 對事物願意關注或了解；不必同時喜悅。 | 願意關注或了解，包含被事物深深吸引；單純集中注意力不必然是感興趣。 |
| `enthusiasm` | 熱忱 | Positive | 對某事積極投入並有熱情。 | 偏持續的投入意願，不等於短暫的 excitement 或單純的 interest。 |

## 認知狀態

| 標籤 | 中文名稱 | 方向 | 定義 | 判讀界線 |
| --- | --- | --- | --- | --- |
| ◆ `confusion` | 困惑 | Ambiguous | 不理解或不確定如何解讀；未必感到不滿。 | — |
| `doubt` | 懷疑 | Ambiguous | 對某事的真實性或可靠性存疑。 | 不是單純不理解的 confusion，也不是負面評價的 disapproval。 |
| ◆ `realization` | 恍然大悟 | Ambiguous | 突然理解或意識到；得知的內容可好可壞。 | — |

## 標註狀態

| 標籤 | 中文名稱 | 方向 | 定義 | 判讀界線 |
| --- | --- | --- | --- | --- |
| ◆ `neutral` | 中性 | — | 資訊足夠，但當前說話者沒有明顯表達上述情緒或線索。 | 完整客觀敘述若沒有說話者的情緒或線索，可標中性；客觀描述他人的情緒不代表說話者有同樣感受。不因沒有選出其他標籤就自動選 neutral。 |
| `unknown` | 難以判斷／資訊不足 | — | 文字截斷或關鍵語境缺失，以致無法判斷當前說話者表達何種情緒或線索。 | 需有無法判讀的具體原因（包含缺乏前後文而無法判斷是字面情緒或反諷）；完整客觀敘述若無情緒或線索，應選 neutral。不只因句子短就選 unknown；已有明確感受但方向不定時，選相應的 Ambiguous 標籤。 |

## 定義補充與研究依據

- 愛與情感依附若同時有欽佩線索，可並列 admiration；這不表示 adoration 自動帶出 admiration。
- jealousy 與 envy 的典型情境可區分，但日常詞義有重疊。[Parrott 與 Smith](https://pubmed.ncbi.nlm.nih.gov/8326472/)
- guilt 較常涉及對他人的傷害，regret 也可只涉及自己的損失。[Zeelenberg 與 Breugelmans](https://pubmed.ncbi.nlm.nih.gov/18837609/)
- embarrassment 與 shame 的情境有別；awkwardness 的界線是本專案工作定義。[Keltner 與 Buswell](https://greatergood.berkeley.edu/dacherkeltner/docs/keltner.buswell.1996.pdf)
- boredom 可與其他負向情緒區分，不能只依「無聊」一詞判斷說話者的感受。[研究](https://pubmed.ncbi.nlm.nih.gov/27709976/)
- nostalgia 可苦樂交織，不預設為悲傷。[Wildschut 等人](https://www.southampton.ac.uk/~crsi/WildschutSedikidesArndtRoutledge2006.pdf)

## 不收錄為標籤的來源詞

[來源對照](taxonomy-survey.md)中，下列詞彙不在可選標籤中。有些可依文本線索選現有標籤，有些沒有固定對照；原因欄僅供重新判讀，不能將外部資料集的來源標籤機械轉換成逐句標註。

| 詞彙 | 處理 | 原因或參照標籤 |
| --- | --- | --- |
| enjoyment／愉快 | 不收錄為標籤 | 與 joy 的一般愉快感受難穩定區分；標註選 joy。 |
| pleasure／愉悅 | 不收錄為標籤 | 一般愉悅感受以 joy 涵蓋；明確安穩知足可選 contentment。 |
| ecstasy／狂喜 | 不收錄為標籤 | 偏強烈喜悅的程度差異，不另分強度；依線索選 joy 或 excitement。 |
| devastation／深受打擊 | 不收錄為標籤 | 依情境選 sadness 或 disappointment。 |
| fury／暴怒 | 不收錄為標籤 | 偏強烈憤怒的程度差異，不另分強度；標註選 anger。 |
| terror／驚恐 | 不收錄為標籤 | 偏強烈恐懼的程度差異，不另分強度；標註選 fear。 |
| surprise (positive)／正向驚訝 | 不收錄為標籤 | surprise 加有線索支持的正向情緒。 |
| surprise (negative)／負向驚訝 | 不收錄為標籤 | surprise 加有線索支持的負向情緒。 |
| impressed／印象深刻、佩服 | 不收錄為標籤 | 依語境選 admiration、approval 或 surprise。 |
| sympathy／同情 | 不收錄為標籤 | 與 compassion 的體恤他人痛苦難穩定區分；有同情線索時選 compassion。 |
| acceptance／接納 | 不收錄為標籤 | 接受某事或現況可能出於喜歡、妥協或無奈；依明確線索選實際感受，不由「接受」直接推定情緒。 |
| craving／強烈渴求 | 不收錄為標籤 | 偏強烈渴望的程度差異，不另分強度；標註選 desire。 |
| apprehension／忐忑、不安 | 不收錄為標籤 | 對未來不利結果的忐忑由 anxiety 涵蓋；若偏當下緊繃可選 nervousness。 |
| anticipation／預期、期待 | 不收錄為標籤 | 單純預期未來結果未必表達感受；中文表達「期待某事」而有期盼、渴望或雀躍線索時，可分別選 hope、desire 或 excitement；若偏擔憂則選 anxiety。客服套語「期待您的光臨」不自動選。 |
| calmness／平靜 | 不收錄為標籤 | 偏身心狀態，不映射 relief。 |
| empathic pain／共感痛苦 | 不收錄為標籤 | 過於細緻，不自動視為 compassion。 |
| aesthetic appreciation／美感欣賞 | 不收錄為標籤 | 審美感受不同於對人的欽佩；本階段不增設此類，也不硬映射 admiration。 |
| faithfulness／忠誠、忠貞 | 不收錄為標籤 | 關係承諾，不等於 trust。 |
| entrancement／入迷 | 不收錄為標籤 | 偏被事物吸引的程度差異，不另分強度；標註選 interest。 |
| concentration／專注 | 不收錄為標籤 | 認知狀態，不等於 interest。 |
| contemplation／沉思 | 不收錄為標籤 | 思考活動，不等於 confusion。 |
| preparedness／準備就緒 | 不收錄為標籤 | 準備狀態，不代表說話者表達了特定情緒。 |
| determination／決心 | 不收錄為標籤 | 行動意志較抽象。 |
| distress／苦惱 | 不收錄為標籤 | 範圍太廣，依文本尋找具體情緒。 |
| pain／痛苦 | 不收錄為標籤 | 身體痛與心理痛不能直接映射成同一情緒。 |
| tiredness／疲倦 | 不收錄為標籤 | 偏身心狀態，不映射 boredom。 |
| sentimentality／感懷 | 不收錄為標籤 | 涵義較廣，依文本判斷具體感受。 |
| sarcasm／反諷、挖苦 | 不收錄為標籤 | 屬表達方式，另行處理。 |

## 來源詞彙以外的處理

來源範圍見[來源對照](taxonomy-survey.md)。下表列出不在來源對照中的現有標籤，以及討論過但未採用的詞。`neutral` 是來源已有的標註狀態，未計入詞彙表；現有標籤的意義與界線以上表及 JSONL 為準。

| 詞彙 | 處理 | 補充 |
| --- | --- | --- |
| happiness／開心、高興 | 不收錄為標籤 | 與 joy 的一般開心感受幾乎同義；標註選 joy。 |
| hopelessness／絕望 | 保留細標籤 | 見[評價與處境判斷](#評價與處境判斷)。 |
| wistfulness／惆悵 | 不收錄為標籤 | 英文常偏留戀過往，中文「惆悵」也可只指失意，界線不穩定；依具體線索選 nostalgia、sadness 或 disappointment。 |
| helplessness／無助感 | 保留標籤 | 見[評價與處境判斷](#評價與處境判斷)。 |
| unknown／難以判斷 | 保留標註狀態 | — |
| upset／難受、心情不好 | 不收錄為標籤 | 可指多種情緒，亦不等於 depression／憂鬱；不因無此標籤就選中性。 |
| 遺憾 | 不收錄為標籤 | 為自己選擇惋惜偏 regret，期待落空偏 disappointment；「很遺憾通知您」可能只是禮貌措辭。 |
| 羨慕 | 不收錄為標籤 | 本分類的負向 envy 限帶不舒服的比較；單純欣賞或渴望可考慮 admiration 或 desire。 |
| 無奈 | 不收錄為標籤 | 覺得無力改變處境可依線索選 helplessness；若帶難過、期待落空或不耐，可並列 sadness、disappointment 或 annoyance。 |
| 委屈 | 不收錄為標籤 | 因受不公對待或誤解而難過，可依線索選 sadness，並視語境並列 anger、annoyance 或 helplessness。 |
| 心疼、不捨 | 不收錄為標籤 | 對他人受苦或離別的體恤與牽掛，可依線索選 compassion、caring 或 love，若同時難過可並列 sadness。 |
| 心酸、鼻酸 | 不收錄為標籤 | 偏內心悲傷或被觸動，可依線索選 sadness；若涉及感激或回想往事，可並列 gratitude 或 nostalgia。 |

## 分類版本

`taxonomy_version` 記錄一組情緒標註所依據的分類識別名稱，不是來源文本或標註檔格式的版本。已定稿的分類使用帶版本名稱的檔案，讓程式固定讀取所需版本；Git 保留修改歷史。目前 `taxonomy-fine.jsonl` 是本專案定稿的 `fine` 分類，`taxonomy-draft.jsonl` 則保留供日後編修下一版。定稿後不改標籤 ID、意義或界線；不影響選標的來源資訊與分組中繼資料可補正。

| 版本 | 分類檔 | 說明 |
| --- | --- | --- |
| `fine` | [taxonomy-fine.jsonl](taxonomy-fine.jsonl) | 本專案標註用的細分類。訓練時依[訓練映射](taxonomy-map.md#訓練映射)轉換為目標類別。 |
| `go` | [taxonomy-go.jsonl](taxonomy-go.jsonl) | 依 [GoEmotions 官方標籤順序](https://raw.githubusercontent.com/google-research/google-research/master/goemotions/data/emotions.txt)列出 27 類加 `neutral`；方向取自[官方對照](https://raw.githubusercontent.com/google-research/google-research/master/goemotions/data/sentiment_mapping.json)，繁中定義譯自[論文附錄 A](https://aclanthology.org/2020.acl-main.372.pdf)。`unknown` 不屬原分類。 |

### 分類更新

後續新增或移除標籤、修改會影響選標的定義或界線時，在 `taxonomy-draft.jsonl` 編修下一版；定稿後另存帶版本名稱的檔案，並在上表記錄變更的標籤 ID、需回查的舊標籤或狀態。標籤 ID 不改作另一個意思；若原概念被拆分或取代，建立新 ID 並記錄舊 ID 的處理方式。純錯字、`sources` 或 `label_kind` 的中繼資料補正，在標籤 ID、定義與選標界線不變時，不變更 `taxonomy_version`，也不使既有標註失效。

已人工確認的舊標註仍保留原 `taxonomy_version` 與 `verified`，不直接宣稱符合新版。新增標籤也可能影響舊的 `neutral` 或相近標籤；需依版本變更列出候選記錄，再人工複核。建立新版訓練資料時，只納入已依新版確認，或有明確相容規則的舊版記錄。
