# 情緒分類

**範圍**：說話者在文本及可得語境中表達的感受。方向使用 **Positive／Negative／Ambiguous**（正向／負向／模糊），表示標籤通常的情感傾向；同一筆短文本可有多種感受。Ambiguous 表示線索明確、但正負依語境而定；「中性」與資訊不足的「unknown／難以判斷」另列，不屬於這三種方向。分類是專案使用的概念分組，不表示每一類都是瞬時情緒。中英文名稱是標註用的工作對譯；兩種語言的日常用法未必一對一，界線以表中說明為準。

**目前定稿版（`fine`）共 58 個可選標籤**：45 個情緒細標籤（收攏為 **28 個家族**）、11 個輔助標籤，以及 2 個標註狀態（`neutral`、`unknown`）。訓練輸出與資料排除規則見[訓練映射](#訓練映射)。

每列有一個代表細類，並保留有明確區辨線索的其他細類；難以穩定區分的近義詞或單純強度差異不另設標籤。**◆** 表示 [GoEmotions](https://aclanthology.org/2020.acl-main.372/) 原有標籤；「核心」為 Ekman 六類加上輕蔑。七個來源系統的詞彙見[來源對照](taxonomy-survey.md)；來源中出現的詞不會自動加入本分類。GoEmotions 的 27 個情緒標籤 ID 與 `neutral` 均保留於目前版本，依本專案用途分列情緒、輔助線索與標註狀態；中文定義與界線以本表為準。

[JSONL 版](taxonomy-fine.jsonl)供後續標註程式或 LLM 讀取：**每行一個獨立標籤**，含中英文名稱、正負向、定義、必要的區辨說明、標籤用途與來源；`auxiliary_kind` 補充輔助標籤的線索類型，`exclusive: true` 表示該標籤必須單獨使用。細標籤保留供標註；幾乎同義而缺乏穩定區辨線索的詞，統一使用現有標籤。訓練時預計依家族收攏，具體規則由版本化映射檔定義，不寫入此 JSONL。家族只是較容易理解的主要歸屬，並非互斥或窮盡的心理學分類：同一段文本有各自線索時，可以並列其他細標籤或家族；每個標籤都需有說話者表達的可辨識線索，不因選了細類就自動補上較寬的標籤。文本提到他人的情緒、使用禮貌用語或敘述情緒事件，都不代表說話者有相同感受；說話者直接表達感受則可選。標註不另考慮情緒強度，偏向強度差異的非 GoEmotions 來源詞也不另設標籤。`sources` 記錄已確認的來源，不保證定義完全相同，也不保證列出[來源對照](taxonomy-survey.md)的每一個詞形對應；空陣列表示目前尚未記錄來源。

**目前定稿版為 `fine`。** `taxonomy-draft.jsonl` 供日後編修下一版；定稿分類另存為 `taxonomy-fine.jsonl`，供標註與檢查程式固定讀取。做法見文末[分類版本](#分類版本)。

| 方向 | 家族 | 代表細類 | 其他細類 | 意義與界線 |
| --- | --- | --- | --- | --- |
| Positive | **喜悅／興奮**（核心） | ◆ joy／喜悅 | ◆ excitement／興奮 | joy 概括一般開心、愉快與享受，不再細分 happiness、enjoyment、pleasure、ecstasy；excitement 偏熱切激動。被逗樂或知足滿意另有獨立家族，有各自的感受線索時仍可並列。GoEmotions 發現 joy／excitement 標註相關，支持訓練時收攏，不表示兩者同義。[GoEmotions](https://aclanthology.org/2020.acl-main.372.pdf) |
| Positive | **有趣／好笑** | ◆ amusement／覺得有趣或好笑 | — | 覺得好玩、被逗樂或被娛樂，不泛指所有愉快。 |
| Positive | **滿足／滿意** | contentment／滿足 | satisfaction／滿意 | contentment 偏安穩知足；satisfaction 偏對結果或現況符合期待而感到滿意。純粹評價「結果不錯」而無感受線索可選 approval；有各自線索時仍可並列。 |
| Positive | **喜愛／愛** | ◆ love／愛、喜愛 | adoration／崇愛、romance／浪漫情愛 | 對人、事物或理念有愛與情感依附，不限浪漫；adoration 指帶崇敬或理想化的喜愛，不只表示愛得更強烈；romance 限戀愛的情感。欽佩或渴望另有明確線索時，可並列 admiration 或 desire。 |
| Positive | **關懷** | ◆ caring／關懷 | compassion／同情、憐憫 | caring 泛指關心他人福祉；compassion 偏體恤他人痛苦，也涵蓋有同情線索的 sympathy。看到別人遇事並不自動代表說話者有這些感受。 |
| Positive | **欽佩** | ◆ admiration／欽佩 | — | 欣賞他人值得尊敬的特質或作為。 |
| Positive | **自豪** | ◆ pride／自豪 | triumph／勝利感 | pride 因自己或認同對象的成就而驕傲；triumph 偏達成目標或克服阻礙後的勝利感。若文本也明確高興，可並列 joy；對他人值得尊敬的特質則偏 admiration。臉部與身體表達研究能區分勝利感，但本分類仍先收攏訓練。[表達研究](https://pmc.ncbi.nlm.nih.gov/articles/PMC6917997/) |
| Positive | **感激** | ◆ gratitude／感激 | — | 因受惠於他人而感謝，對他人的幫助、分享或善意道謝可選；純公文結尾、無特定受惠內容的客套套語或反諷道謝不自動選。 |
| Positive | **渴望** | ◆ desire／渴望 | — | 想得到某人、物或結果。想要某事不表示同時快樂或愛慕，也不只憑「想」字推定情緒。 |
| Positive | **樂觀** | ◆ optimism／樂觀 | hope／希望 | optimism 偏預期未來有好結果；hope 是期盼好結果仍有可能，即使信心不高。保留兩個細標籤供標註，訓練時收攏至此家族。 |
| Positive | **如釋重負** | ◆ relief／如釋重負 | — | 壓力、擔憂或威脅解除後的安心。 |
| Negative | **悲傷**（核心） | ◆ sadness／悲傷 | ◆ grief／悲痛 | sadness 泛指難過；grief 須有重大失去或喪失的語境線索，單純悲傷程度強烈仍選 sadness。期待落空可標 disappointment；回想過去而留戀可標 nostalgia；有悲傷線索時仍可並列。GoEmotions 的模型常混淆 grief／sadness，故暫收攏訓練，不否定情境差別。[GoEmotions](https://aclanthology.org/2020.acl-main.372.pdf) |
| Negative | **孤獨感** | loneliness／孤獨感 | — | 主觀感到想要的人際連結不足；不等於客觀獨處，也不必同時悲傷。 |
| Negative | **失望** | ◆ disappointment／失望 | — | 期待落空而失落或不滿，不必同時悲傷。 |
| Negative | **無聊** | boredom／無聊 | — | 想投入有意思或令人滿足的活動卻無法投入；僅評論「這部片很無聊」不等於說話者感到無聊。[研究](https://pubmed.ncbi.nlm.nih.gov/27709976/)支持與其他負向情緒區分。 |
| Negative | **憤怒／煩躁**（核心） | ◆ anger／憤怒 | ◆ annoyance／煩躁 | anger 偏對阻礙、不公或冒犯生氣，常帶責備或抗議；annoyance 偏受打擾、反覆不順或瑣事引起的不耐，不必認為對方有過錯。兩者可重疊，不只依強度區分；訓練時先收攏。GoEmotions 的 anger／annoyance 標註相關；EmpatheticDialogues 也提出可將相近強度詞收攏。[GoEmotions](https://aclanthology.org/2020.acl-main.372.pdf)、[EmpatheticDialogues](https://aclanthology.org/P19-1534.pdf) |
| Negative | **恐懼**（核心） | ◆ fear／恐懼 | horror／驚駭 | 面對危險、威脅或損失而害怕；horror 偏遭遇駭人事物而震駭，不只是更強的 fear；單純非常害怕仍選 fear。若也有出乎預期或噁心線索，可並列 surprise／disgust。不能只因事件可怕就推定說話者害怕；EmpatheticDialogues 指出可把 afraid／terrified 收攏成較粗的類別。[EmpatheticDialogues](https://aclanthology.org/P19-1534.pdf) |
| Negative | **緊張** | ◆ nervousness／緊張 | anxiety／焦慮 | nervousness 偏當下緊繃、不安；anxiety 偏擔心未來不利結果，也涵蓋忐忑不安的 apprehension。兩者可重疊，不作臨床診斷；GoEmotions 的 nervousness 定義也涵蓋 anxiety，因此訓練先收攏。[GoEmotions](https://aclanthology.org/2020.acl-main.372.pdf) |
| Negative | **厭惡**（核心） | ◆ disgust／厭惡 | — | 對對象噁心或強烈反感，不等於憎恨。 |
| Negative | **輕蔑**（增列核心） | contempt／輕蔑 | — | 看低、鄙視或不屑某人。 |
| Negative | **憎恨** | hate／憎恨 | — | 對特定對象有強烈敵意；可能伴隨厭惡，但不等同厭惡。 |
| Negative | **嫉妒／羨妒** | jealousy／嫉妒、吃醋 | envy／羨妒、眼紅 | jealousy 偏擔心重視的關係或關注被取代；envy 偏比較他人優勢而感到不舒服。研究區分兩者的典型情境，但日常詞義有重疊；保留細選，訓練先收攏。單純欣賞他人不算負向 envy。[Parrott 與 Smith](https://pubmed.ncbi.nlm.nih.gov/8326472/) |
| Negative | **後悔／自責** | ◆ remorse／懊悔 | regret／後悔、guilt／愧疚 | 都涉及對自己先前選擇或行為的難受；regret 可只想改變選擇，guilt 偏認為自己傷害他人或違反責任，remorse 偏對過錯懊悔。研究發現 guilt 較常涉及對他人的傷害，regret 也可只涉及自己的損失；保留細選，訓練先收攏。[Zeelenberg 與 Breugelmans](https://pubmed.ncbi.nlm.nih.gov/18837609/) |
| Negative | **尷尬／羞愧** | ◆ embarrassment／尷尬 | shame／羞愧、awkwardness／不自在 | embarrassment 偏公開社交失誤或被注視；shame 偏未達自身重要標準而對自己作負面評價；awkwardness 偏社交彆扭，不必犯錯。研究支持 embarrassment 與 shame 的情境有別；awkwardness 的界線是本專案工作定義。GoEmotions 的 embarrassment 定義仍包含 shame。細標籤分開，訓練先收攏。[Keltner 與 Buswell](https://greatergood.berkeley.edu/dacherkeltner/docs/keltner.buswell.1996.pdf)、[GoEmotions](https://aclanthology.org/2020.acl-main.372.pdf) |
| Negative | **悲觀** | pessimism／悲觀 | hopelessness／絕望 | 對未來結果抱有負面預期；絕望偏向認為重要的好結果已無望，常伴無助，但兩者不等同。 |
| Ambiguous | **驚訝**（核心） | ◆ surprise／驚訝 | — | 事情出乎預期；驚喜、驚恐可再與喜悅或恐懼並列。 |
| Ambiguous | **敬畏／震撼** | awe／敬畏、震撼 | — | 面對宏大或超出原有理解的事物；不固定拆成 admiration＋surprise，視文本線索可與其他情緒並列。 |
| Ambiguous | **懷舊** | nostalgia／懷舊 | — | 回想曾珍視的過去而生留戀，可能兼有溫暖與失落；單純提到往事不算。若文本同時明顯表達喜悅、孤獨或悲傷，可並列相應標籤。懷舊研究指出其感受可苦樂交織，故列為 Ambiguous，不預設為悲傷。[Wildschut 等人](https://www.southampton.ac.uk/~crsi/WildschutSedikidesArndtRoutledge2006.pdf) |

## 其他分類

這裡列出 **11 個輔助標籤**與 **2 個標註狀態**。輔助標籤涵蓋立場、認知與處境感受等線索；有說話者的表達線索時，可與情緒並列。

| 方向 | 類型 | 標籤 | 意義與界線 |
| --- | --- | --- | --- |
| Positive | 立場／評價 | ◆ approval／認同 | 對某人或事持肯定看法；不必同時喜悅或滿足。若確實感到滿意，可並列 satisfaction。 |
| Negative | 立場／評價 | ◆ disapproval／不贊同（否定） | 對某人或事持負面評價；純事實否定不算。 |
| Negative | 處境感受 | helplessness／無助感 | 主觀上覺得無力改變或應對處境；可伴隨悲傷、恐懼或焦慮，不等同其中任何一種。 |
| Positive | 關係／信念 | trust／信任 | 相信對方可靠、願意信賴；不必同時喜愛。 |
| Ambiguous | 認知線索 | ◆ curiosity／好奇 | 想知道或探索；未必感到愉快。 |
| Ambiguous | 認知線索 | ◆ confusion／困惑 | 不理解或不確定如何解讀；未必感到不滿。 |
| Ambiguous | 認知線索 | doubt／懷疑 | 對真實性或可靠性存疑；不同於不理解或負面評價。 |
| Ambiguous | 認知線索 | ◆ realization／恍然大悟 | 突然理解或意識到；得知的內容可好可壞。 |
| Positive | 認知線索 | interest／感興趣 | 願意關注或了解，包含被事物深深吸引；單純集中注意力不等於感興趣，也不必同時喜悅。 |
| Positive | 動機／投入 | enthusiasm／熱忱 | 積極想投入某事；不等於短暫興奮或單純感興趣。 |
| Positive | 自我評估 | confidence／自信 | 相信自己有能力或判斷力；不同於樂觀或自豪。 |
| — | 標註狀態 | ◆ neutral／中性 | 資訊足夠且當前說話者沒有明顯表達上述情緒或線索，例如完整的客觀敘述；客觀描述他人的情緒也可屬中性。不因沒有選出其他標籤就自動選中性。 |
| — | 標註狀態 | unknown／難以判斷（資訊不足） | 文字截斷或關鍵語境缺失（包含缺乏前後文而無法判斷是字面情緒或反諷），以致無法判斷說話者表達的情緒或線索；不只因句子短就選。完整客觀敘述偏中性；已有明確感受但方向依語境而定，應選相應的 Ambiguous 標籤。 |

## 不收錄為標籤的來源詞

[來源對照](taxonomy-survey.md)的 82 個詞中，下列 28 個不在可選標籤中。有些可依文本線索選現有標籤，有些沒有固定對照；原因欄僅供重新判讀，不能將外部資料集的來源標籤機械轉換成逐句標註。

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

[來源對照](taxonomy-survey.md)收錄七套來源的 82 個對照詞彙。下表列出不在來源對照中的現有標籤，以及討論過但未採用的詞。`neutral` 是來源已有的標註狀態，未計入詞彙表；現有標籤的意義與界線以上表及 JSONL 為準。

| 詞彙 | 處理 | 補充 |
| --- | --- | --- |
| happiness／開心、高興 | 不收錄為標籤 | 與 joy 的一般開心感受幾乎同義；標註選 joy。 |
| hopelessness／絕望 | 保留細標籤 | 悲觀家族。 |
| wistfulness／惆悵 | 不收錄為標籤 | 英文常偏留戀過往，中文「惆悵」也可只指失意，界線不穩定；依具體線索選 nostalgia、sadness 或 disappointment。 |
| helplessness／無助感 | 保留輔助標籤 | 列於其他分類。 |
| unknown／難以判斷 | 保留標註狀態 | — |
| upset／難受、心情不好 | 不收錄為標籤 | 可指多種情緒，亦不等於 depression／憂鬱；不因無此標籤就選中性。 |
| 遺憾 | 不收錄為標籤 | 為自己選擇惋惜偏 regret，期待落空偏 disappointment；「很遺憾通知您」可能只是禮貌措辭。 |
| 羨慕 | 不收錄為標籤 | 本分類的負向 envy 限帶不舒服的比較；單純欣賞或渴望可考慮 admiration 或 desire。 |
| 無奈 | 不收錄為標籤 | 覺得無力改變處境可依線索選 helplessness；若帶難過、期待落空或不耐，可並列 sadness、disappointment 或 annoyance。 |
| 委屈 | 不收錄為標籤 | 因受不公對待或誤解而難過，可依線索選 sadness，並視語境並列 anger、annoyance 或 helplessness。 |
| 心疼、不捨 | 不收錄為標籤 | 對他人受苦或離別的體恤與牽掛，可依線索選 compassion、caring 或 love，若同時難過可並列 sadness。 |
| 心酸、鼻酸 | 不收錄為標籤 | 偏內心悲傷或被觸動，可依線索選 sadness；若涉及感激或回想往事，可並列 gratitude 或 nostalgia。 |

## 分類版本

`taxonomy_version` 記錄一組情緒標註所依據的分類識別名稱，不是來源文本或標註檔格式的版本。已定稿的分類使用帶版本名稱的檔案，讓程式固定讀取所需版本；Git 保留修改歷史。目前 `taxonomy-fine.jsonl` 是本專案定稿的 `fine` 分類，`taxonomy-draft.jsonl` 則保留供日後編修下一版。定稿後不改標籤 ID、意義或界線；不影響選標的來源資訊可補正。

| 版本 | 分類檔 | 說明 |
| --- | --- | --- |
| `fine` | `taxonomy/taxonomy-fine.jsonl` | 本專案標註用的細分類。訓練時依[訓練映射](#訓練映射)轉換為目標類別。 |
| `go` | `taxonomy/taxonomy-go.jsonl` | 依 [GoEmotions 官方標籤順序](https://raw.githubusercontent.com/google-research/google-research/master/goemotions/data/emotions.txt)列出 27 類加 `neutral`；方向取自[官方對照](https://raw.githubusercontent.com/google-research/google-research/master/goemotions/data/sentiment_mapping.json)，繁中定義譯自[論文附錄 A](https://aclanthology.org/2020.acl-main.372.pdf)。`unknown` 不屬原分類。 |

### 訓練映射

映射檔依 `mapping-{source_version}-to-{target_version}-{mapping_version}.json` 命名，檔內也分別記錄這三個欄位。

`fine`→`family` 的[映射檔](mapping-fine-to-family-v1.json)輸出 **40 類**：28 個情緒家族、11 個輔助標籤及 `neutral`。`unknown` 保留為原始標註狀態，列入 `unmapped_sources`，不作為模型輸出。

含有任一 `unmapped_sources` 標籤的整筆資料，在套用該映射的訓練、驗證與測試中排除，不轉成全零 target 或其他標籤。原始標註、合併檔及固定切分檔保留這些紀錄。

`go` 的中文名稱沿用本專案譯名。GoEmotions 的 `neutral` 用於無法確定文本表達任何列出情緒的情況；本專案 `fine` 另將資訊不足列為 `unknown`，兩者不直接互換。

`fine`→`go` 的[映射檔](mapping-fine-to-go-v1.json)維持 Go 的 28 個輸出類別。無可靠對應的 `fine` 標籤列在 `unmapped_sources`，依上述規則排除。

`fine`→`go-compact` 的[映射檔](mapping-fine-to-go-compact-v1.json)輸出 **24 類**（含 `neutral`）。以 `go` 映射為基礎，進一步將 `annoyance` 併入 `anger`、`excitement` 併入 `joy`、`grief` 併入 `sadness`、`nervousness` 併入 `fear`。其餘來源映射與未映射標籤沿用 `go`；其中 `anxiety` 經收攏後也輸出為 `fear`，此輸出涵蓋害怕、緊張與焦慮。這是專案的精簡方案，不是 GoEmotions 官方分類，也不改動原始 fine 標註定義。

### 分類更新

後續新增或移除標籤、修改會影響選標的定義或界線時，在 `taxonomy-draft.jsonl` 編修下一版；定稿後另存帶版本名稱的檔案，並在上表記錄變更的標籤 ID、需回查的舊標籤或狀態。標籤 ID 不改作另一個意思；若原概念被拆分或取代，建立新 ID 並記錄舊 ID 的處理方式。純錯字或 `sources` 補正不使既有標註自動失效。

已人工確認的舊標註仍保留原 `taxonomy_version` 與 `verified`，不直接宣稱符合新版。新增標籤也可能影響舊的 `neutral` 或相近標籤；需依版本變更列出候選記錄，再人工複核。建立新版訓練資料時，只納入已依新版確認，或有明確相容規則的舊版記錄。
