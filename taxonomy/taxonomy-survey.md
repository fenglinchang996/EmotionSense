# 情緒詞彙來源對照

這是[分類表](taxonomy-map.md)的詞彙索引，不是另一套分類。七套來源共有 **82 個**不同英文名稱，不計中性等標註狀態。詞彙欄以名詞為主；EmpatheticDialogues 的原始標籤多為形容詞，列在來源欄的 `ED（原詞）` 中。`impressed` 沒有精確的情緒名詞對應，保留原詞。表中「現有標籤」表示已在目前分類中，不保證不同來源的定義完全一致；「候選」尚未納入標註。

來源縮寫：**E**＝[Ekman](https://www.paulekman.com/universal-emotions/)、**P**＝[Plutchik](https://kli.ac.at/webroot/files/file/Evolution%20%26%20Cognition/2001%207-2.pdf)、**S**＝[SemEval-2018](https://aclanthology.org/S18-1001/)、**W**＝[GEW](https://www.unige.ch/cisa/gew)、**Go**＝[GoEmotions](https://aclanthology.org/2020.acl-main.372/)、**H**＝[Hume 2024 年官方文件存檔](https://web.archive.org/web/20240328121105/https://dev.hume.ai/docs/expression-measurement-api/overview)的 *Emotional Language* 類別、**ED**＝[EmpatheticDialogues 論文](../reference/rashkin-etal-2019-empathetic-dialogues.pdf)圖 3 的 32 個標籤。**Go** 以粗體標示；「P 組合」是 Plutchik 的複合情緒。中文及簡述是本專案的工作譯法。

[Gagne 與 Dayan（2023）論文](../reference/gagne-dayan-2023-inner-sentiments-of-a-thought.pdf)指出，Hume 的 53 類文字模型承接 GoEmotions 使用的 27 類模型，並以更多人類標註的英文 Reddit 短留言訓練。論文未逐類說明新增標籤的選取或驗證；H 的完整名稱取自官方文件存檔，兩份資料的模型版本是否完全一致未經確認。因此 **H 是詞彙來源，不代表逐類驗證，也不代表繁體中文適用性**。

EmpatheticDialogues 彙整既有情緒預測資料集的詞彙；說話者選一個感受詞，描述相關情境，再進行對話。**ED 是說話者自選的情境層級標籤，不是逐句重新判讀的情緒標註**。名詞對照與中文說明由本專案整理，不表示論文把近義詞合併。

| 詞彙 | 意義／界線 | 所屬系統 | 與目前分類對照 |
| --- | --- | --- | --- |
| enjoyment／愉快 | 享受、感到快樂；與 joy 相近。 | E | 現有標籤 |
| joy／喜悅 | 高興、快樂。 | P、S、W、**Go**、H、ED（joyful） | 現有標籤 |
| sadness／悲傷 | 難過、哀傷。 | E、P、S、W、**Go**、H、ED（sad） | 現有標籤 |
| loneliness／孤獨感 | 缺少想要的連結而感到孤單；不等於獨處。 | ED（lonely） | 候選；可能伴隨 sadness，但不同義。 |
| devastation／深受打擊 | 因重大打擊而強烈痛苦或失落。 | ED（devastated） | 候選；依情境可接近 sadness 或 disappointment。 |
| anger／憤怒 | 生氣、對阻礙或冒犯不滿。 | E、P、S、W、**Go**、H、ED（angry） | 現有標籤 |
| fury／暴怒 | 極強烈的憤怒。 | ED（furious） | 候選；接近高強度 anger。 |
| fear／恐懼 | 面對威脅或損失而害怕。 | E、P、S、W、**Go**、H、ED（afraid） | 現有標籤 |
| terror／驚恐 | 極強烈的恐懼。 | ED（terrified） | 候選；接近高強度 fear。 |
| disgust／厭惡 | 噁心或強烈反感。 | E、P、S、W、**Go**、H、ED（disgusted） | 現有標籤 |
| surprise／驚訝 | 事情出乎預期，本身不定正負。 | E、P、S、**Go**、ED（surprised） | 現有標籤 |
| horror／驚駭 | 面對可怕之事而強烈震驚或反感。 | H | 候選；近於 fear，可伴 surprise、disgust。 |
| surprise (positive)／正向驚訝 | 對出乎意料且有利之事的反應。 | H | 候選；可用 surprise 加相關正向情緒表達。 |
| surprise (negative)／負向驚訝 | 對出乎意料且不利之事的反應。 | H | 候選；可用 surprise 加相關負向情緒表達。 |
| awe／敬畏、震撼 | 面對宏大或超乎理解之事而震撼；可正可負。 | H | 候選；可與 surprise、admiration 或 fear 重疊。 |
| pleasure／愉悅 | 舒適、快樂的體驗。 | W | 現有標籤 |
| ecstasy／狂喜 | 極強烈的喜悅。 | H | 候選；近於高強度的 joy。 |
| amusement／覺得有趣或好笑 | 覺得好玩、被逗樂或被娛樂。 | W、**Go**、H | 現有標籤 |
| excitement／興奮 | 熱切、雀躍或激動。 | **Go**、H、ED（excited） | 現有標籤 |
| enthusiasm／熱忱 | 對某事積極投入且充滿熱情。 | H | 候選；近於 excitement、interest。 |
| contentment／滿足 | 安穩、知足的正向感受。 | W、H、ED（content） | 現有標籤 |
| confidence／自信 | 對自己能力或判斷有把握。 | ED（confident） | 候選；不等於對未來樂觀。 |
| satisfaction／滿意 | 對結果或現況感到符合期待。 | H | 候選；近於 contentment 或 approval。 |
| calmness／平靜 | 平穩、不緊繃；未必愉快或滿足。 | H | 候選；可與 contentment 重疊，但不同義。 |
| relief／如釋重負 | 壓力解除後安心。 | W、**Go**、H | 現有標籤 |
| love／愛、喜愛 | 對人或對象有愛與情感依附，不限浪漫。 | P 組合（joy＋acceptance）、S、W、**Go**、H | 現有標籤 |
| adoration／崇愛 | 對人深切愛慕或崇敬。 | H | 候選；近於 love，語意更強。 |
| romance／浪漫情愛 | 與戀愛、親密吸引有關的情感。 | H | 候選；love 的特定型態。 |
| caring／關懷 | 關心他人福祉。 | **Go**、ED（caring） | 現有標籤 |
| compassion／同情、憐憫 | 體恤他人痛苦。 | W | 現有標籤 |
| sympathy／同情 | 因他人的遭遇而關切或感到難受。 | H | 候選；近於 compassion。 |
| empathic pain／共感痛苦 | 因感受到他人的痛苦而自己也難受。 | H | 候選；近於 compassion，強調共同難受。 |
| gratitude／感激 | 因受惠而感謝。 | **Go**、H、ED（grateful） | 現有標籤 |
| admiration／欽佩 | 覺得他人值得尊敬。 | W、**Go**、H | 現有標籤 |
| impressed／印象深刻、佩服 | 對人、表現或結果感到印象深刻；不必然欽佩。 | ED（impressed） | 候選；無精確的情緒名詞對應，保留原詞。 |
| aesthetic appreciation／美感欣賞 | 因美感而欣賞或感動。 | H | 候選；不等於偏向欣賞人的 admiration。 |
| pride／自豪 | 因自己或認同對象的成就而驕傲。 | P 組合（anger＋joy）、W、**Go**、H、ED（proud） | 現有標籤 |
| triumph／勝利感 | 達成目標或克服困難後感到勝利。 | H | 候選；可與 pride、joy 重疊。 |
| approval／認同 | 對某事持正面評價。 | **Go** | 現有標籤 |
| acceptance／接納 | 接受某人或事，不必然喜歡。 | P | 現有標籤 |
| trust／信任 | 相信某人或某事可靠。 | S、ED（trusting） | 現有標籤 |
| faithfulness／忠誠、忠貞 | 對人或關係維持忠實承諾。 | ED（faithful） | 候選；關係態度，不等於信任對方。 |
| interest／感興趣 | 願意注意、了解某事。 | W、H | 現有標籤 |
| entrancement／入迷 | 被事物深深吸引、投入其中。 | H | 候選；近於強烈的 interest。 |
| concentration／專注 | 注意力集中在一件事上。 | H | 候選；認知狀態，不等於 interest。 |
| contemplation／沉思 | 仔細思考或反省。 | H | 候選；認知狀態，不等於 confusion。 |
| curiosity／好奇 | 想知道或探索。 | **Go** | 現有標籤 |
| desire／渴望 | 想得到某人、物或結果。 | **Go**、H | 現有標籤 |
| craving／強烈渴求 | 強烈想得到或體驗某事物。 | H | 候選；近於較強的 desire。 |
| anticipation／預期、期待 | 留意未來事件，可能正向也可能緊張。 | P、S、ED（anticipating） | 現有標籤 |
| preparedness／準備就緒 | 認為自己已準備好應對將來之事。 | ED（prepared） | 候選；準備狀態，非單一情緒。 |
| optimism／樂觀 | 對未來抱有希望或信心。 | P 組合（anticipation＋joy）、S、**Go** | 現有標籤 |
| hope／希望 | 對想要的結果仍抱有可能實現的期待。 | ED（hopeful） | 候選；接近 optimism，但不必確信會成功。 |
| determination／決心 | 堅定要達成目標或採取行動。 | H | 候選；行動意志，不等於 optimism。 |
| realization／恍然大悟 | 突然意識到或理解。 | **Go**、H | 現有標籤 |
| confusion／困惑 | 不理解或不知如何解讀。 | **Go**、H | 現有標籤 |
| doubt／懷疑 | 對某事是否真實或可靠存疑。 | H | 候選；認知線索，不等於 disapproval。 |
| nervousness／緊張 | 不安、焦慮或緊繃，不必涉及恐懼。 | **Go** | 現有標籤 |
| anxiety／焦慮 | 擔憂可能發生的不利結果。 | H、ED（anxious） | 現有標籤 |
| apprehension／忐忑、不安 | 對將來可能的不利情況擔憂。 | ED（apprehensive） | 候選；接近 anxiety。 |
| pessimism／悲觀 | 對未來抱有負面預期。 | S | 現有標籤 |
| disappointment／失望 | 期待落空後失落或不滿。 | W、**Go**、H、ED（disappointed） | 現有標籤 |
| boredom／無聊 | 想投入有意思的事，卻無法投入。 | H | 現有標籤（v2） |
| grief／悲痛 | 重大失去後的深切悲傷。 | **Go** | 現有標籤 |
| distress／苦惱 | 因處境而難受、痛苦；具體情緒未明。 | H | 候選；範圍廣，需依語境判斷 sadness、anxiety 等。 |
| pain／痛苦 | 身體痛感或心理苦痛，兩者需由語境區分。 | H | 候選；主觀感受，非特定情緒。 |
| tiredness／疲倦 | 身心疲乏、精力不足。 | H | 候選；生理／精神狀態，非單一情緒。 |
| nostalgia／懷舊 | 因回想過往而產生的情感；可喜可悲。 | H、ED（nostalgic） | 候選；可與 wistfulness 重疊，但不同義。 |
| sentimentality／感懷 | 因回憶或牽掛而感性、易受觸動。 | ED（sentimental） | 候選；與 nostalgia 部分重疊，語意較廣。 |
| regret／後悔 | 希望自己先前沒有那樣選擇或行動。 | W | 現有標籤 |
| remorse／懊悔 | 後悔且感到自責或有過錯。 | P 組合（sadness＋disgust）、**Go** | 現有標籤 |
| guilt／愧疚 | 因認為自己做錯或未盡責而難受。 | P 組合（joy＋fear）、W、H、ED（guilty） | 現有標籤 |
| shame／羞愧 | 對自身作負面評價；不只是尷尬較強。 | P 組合（fear＋disgust）、W、H、ED（ashamed） | 現有標籤 |
| embarrassment／尷尬 | 因社交失誤、被注視或難為情而不自在。 | **Go**、H、ED（embarrassed） | 現有標籤 |
| awkwardness／不自在 | 在社交情境中感到彆扭、不自然。 | H | 候選；近於 embarrassment，但不必涉及丟臉。 |
| annoyance／煩躁 | 較輕的生氣或不耐。 | **Go**、H、ED（annoyed） | 現有標籤 |
| hate／憎恨 | 對特定對象有強烈敵意，可能伴隨厭惡。 | W | 現有標籤 |
| envy／羨妒 | 比較他人優勢而感到不舒服。 | H | 現有標籤 |
| jealousy／嫉妒、吃醋 | 擔心重視的關係或關注被取代；英文用法可與 envy 重疊。 | ED（jealous） | 現有標籤；原研究未區分 jealousy 與 envy 的界線。 |
| contempt／輕蔑 | 看低、鄙視或不屑某人。 | E（後增）、P 組合（disgust＋anger）、W、H | 現有標籤 |
| disapproval／不贊同（否定） | 對某事持負面評價；純事實否定不算。 | **Go**、H | 現有標籤 |
| sarcasm／反諷、挖苦 | 以反話或嘲弄方式表達，情緒未必固定。 | H | 候選；語用／表演方式，非單一情緒。 |

上表未納入中性：SemEval、GEW、GoEmotions 各有「無情緒／其他／中性」選項。本分類另以 unknown 表示「難以判斷／資訊不足」，與中性分開；[分類表](taxonomy-map.md)列出目前採用的家族與輔助類。
