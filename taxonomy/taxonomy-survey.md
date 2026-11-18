# 情緒詞彙來源對照

這是[分類表](taxonomy-fine.md)的詞彙索引，不是另一套分類。下表七套來源共有 **82 個**不同英文名稱，不計中性等標註狀態。詞彙欄以名詞為主；EmpatheticDialogues 的原始標籤多為形容詞，列在來源欄的 `ED（原詞）` 中。`impressed` 沒有精確的情緒名詞對應，保留原詞。分類採用與否、對照方式及原因以[分類表](taxonomy-fine.md)為準；來源詞不能自動轉換成逐句標註。

來源縮寫：**E**＝[Ekman](https://www.paulekman.com/universal-emotions/)、**P**＝[Plutchik](https://kli.ac.at/webroot/files/file/Evolution%20%26%20Cognition/2001%207-2.pdf)、**S**＝[SemEval-2018](https://aclanthology.org/S18-1001/)、**W**＝[GEW](https://www.unige.ch/cisa/gew)、**Go**＝[GoEmotions](https://aclanthology.org/2020.acl-main.372/)、**H**＝[Hume 2024 年官方文件存檔](https://web.archive.org/web/20240328121105/https://dev.hume.ai/docs/expression-measurement-api/overview)的 *Emotional Language* 類別、**ED**＝[EmpatheticDialogues 論文](../docs/references/rashkin-etal-2019-empathetic-dialogues.pdf)圖 3 的 32 個標籤。**Go** 以粗體標示；「P 組合」是 Plutchik 的複合情緒。中文及簡述是本專案的工作譯法。

[Gagne 與 Dayan（2023）論文](../docs/references/gagne-dayan-2023-inner-sentiments-of-a-thought.pdf)指出，Hume 的 53 類文字模型承接 GoEmotions 使用的 27 類模型，並以更多人類標註的英文 Reddit 短留言訓練。論文未逐類說明新增標籤的選取或驗證；H 的完整名稱取自官方文件存檔，兩份資料的模型版本是否完全一致未經確認。因此 **H 是詞彙來源，不代表逐類驗證，也不代表繁體中文適用性**。

EmpatheticDialogues 彙整既有情緒預測資料集的詞彙；說話者選一個感受詞，描述相關情境，再進行對話。**ED 是說話者自選的情境層級標籤，不是逐句重新判讀的情緒標註**。名詞對照與中文說明由本專案整理，不表示論文把近義詞合併。

| 詞彙 | 意義／界線 | 所屬系統 |
| --- | --- | --- |
| enjoyment／愉快 | 享受、感到快樂；與 joy 相近。 | E |
| joy／喜悅 | 高興、快樂。 | P、S、W、**Go**、H、ED（joyful） |
| sadness／悲傷 | 難過、哀傷。 | E、P、S、W、**Go**、H、ED（sad） |
| loneliness／孤獨感 | 缺少想要的連結而感到孤單；不等於獨處。 | ED（lonely） |
| devastation／深受打擊 | 因重大打擊而強烈痛苦或失落。 | ED（devastated） |
| anger／憤怒 | 生氣、對阻礙或冒犯不滿。 | E、P、S、W、**Go**、H、ED（angry） |
| fury／暴怒 | 極強烈的憤怒。 | ED（furious） |
| fear／恐懼 | 面對威脅或損失而害怕。 | E、P、S、W、**Go**、H、ED（afraid） |
| terror／驚恐 | 極強烈的恐懼。 | ED（terrified） |
| disgust／厭惡 | 噁心或強烈反感。 | E、P、S、W、**Go**、H、ED（disgusted） |
| surprise／驚訝 | 事情出乎預期，本身不定正負。 | E、P、S、**Go**、ED（surprised） |
| horror／驚駭 | 面對可怕之事而強烈震驚或反感。 | H |
| surprise (positive)／正向驚訝 | 對出乎意料且有利之事的反應。 | H |
| surprise (negative)／負向驚訝 | 對出乎意料且不利之事的反應。 | H |
| awe／敬畏、震撼 | 面對宏大或超乎理解之事而震撼；可正可負。 | H |
| pleasure／愉悅 | 舒適、快樂的體驗。 | W |
| ecstasy／狂喜 | 極強烈的喜悅。 | H |
| amusement／覺得有趣或好笑 | 覺得好玩、被逗樂或被娛樂。 | W、**Go**、H |
| excitement／興奮 | 熱切、雀躍或激動。 | **Go**、H、ED（excited） |
| enthusiasm／熱忱 | 對某事積極投入且充滿熱情。 | H |
| contentment／滿足 | 安穩、知足的正向感受。 | W、H、ED（content） |
| confidence／自信 | 對自己能力或判斷有把握。 | ED（confident） |
| satisfaction／滿意 | 對結果或現況感到符合期待。 | H |
| calmness／平靜 | 平穩、不緊繃；未必愉快或滿足。 | H |
| relief／如釋重負 | 壓力解除後安心。 | W、**Go**、H |
| love／愛、喜愛 | 對人或對象有愛與情感依附，不限浪漫。 | P 組合（joy＋acceptance）、S、W、**Go**、H |
| adoration／崇愛 | 對人深切愛慕或崇敬。 | H |
| romance／浪漫情愛 | 與戀愛、親密吸引有關的情感。 | H |
| caring／關懷 | 關心他人福祉。 | **Go**、ED（caring） |
| compassion／同情、憐憫 | 體恤他人痛苦。 | W |
| sympathy／同情 | 因他人的遭遇而關切或感到難受。 | H |
| empathic pain／共感痛苦 | 因感受到他人的痛苦而自己也難受。 | H |
| gratitude／感激 | 因受惠而感謝。 | **Go**、H、ED（grateful） |
| admiration／欽佩 | 覺得他人值得尊敬。 | W、**Go**、H |
| impressed／印象深刻、佩服 | 對人、表現或結果感到印象深刻；不必然欽佩。 | ED（impressed） |
| aesthetic appreciation／美感欣賞 | 因美感而欣賞或感動。 | H |
| pride／自豪 | 因自己或認同對象的成就而驕傲。 | P 組合（anger＋joy）、W、**Go**、H、ED（proud） |
| triumph／勝利感 | 達成目標或克服困難後感到勝利。 | H |
| approval／認同 | 對某事持正面評價。 | **Go** |
| acceptance／接納 | 接受某人或事，不必然喜歡。 | P |
| trust／信任 | 相信某人或某事可靠。 | S、ED（trusting） |
| faithfulness／忠誠、忠貞 | 對人或關係維持忠實承諾。 | ED（faithful） |
| interest／感興趣 | 願意注意、了解某事。 | W、H |
| entrancement／入迷 | 被事物深深吸引、投入其中。 | H |
| concentration／專注 | 注意力集中在一件事上。 | H |
| contemplation／沉思 | 仔細思考或反省。 | H |
| curiosity／好奇 | 想知道或探索。 | **Go** |
| desire／渴望 | 想得到某人、物或結果。 | **Go**、H |
| craving／強烈渴求 | 強烈想得到或體驗某事物。 | H |
| anticipation／預期、期待 | 留意未來事件，可能正向也可能緊張。 | P、S、ED（anticipating） |
| preparedness／準備就緒 | 認為自己已準備好應對將來之事。 | ED（prepared） |
| optimism／樂觀 | 預期未來會有好結果，或對此有信心。 | P 組合（anticipation＋joy）、S、**Go** |
| hope／希望 | 對想要的結果仍抱有可能實現的期待。 | ED（hopeful） |
| determination／決心 | 堅定要達成目標或採取行動。 | H |
| realization／恍然大悟 | 意識到某件事或有所領悟。 | **Go**、H |
| confusion／困惑 | 不理解或不知如何解讀。 | **Go**、H |
| doubt／懷疑 | 對某事是否真實或可靠存疑。 | H |
| nervousness／緊張 | 不安、焦慮或緊繃，不必涉及恐懼。 | **Go** |
| anxiety／焦慮 | 擔憂可能發生的不利結果。 | H、ED（anxious） |
| apprehension／忐忑、不安 | 對將來可能的不利情況擔憂。 | ED（apprehensive） |
| pessimism／悲觀 | 對未來抱有負面預期。 | S |
| disappointment／失望 | 期待落空後失落或不滿。 | W、**Go**、H、ED（disappointed） |
| boredom／無聊 | 想投入有意思的事，卻無法投入。 | H |
| grief／悲痛 | 重大失去後的深切悲傷。 | **Go** |
| distress／苦惱 | 因處境而難受、痛苦；具體情緒未明。 | H |
| pain／痛苦 | 身體痛感或心理苦痛，兩者需由語境區分。 | H |
| tiredness／疲倦 | 身心疲乏、精力不足。 | H |
| nostalgia／懷舊 | 因回想過往而產生的情感；可喜可悲。 | H、ED（nostalgic） |
| sentimentality／感懷 | 因回憶或牽掛而感性、易受觸動。 | ED（sentimental） |
| regret／後悔 | 希望自己先前沒有那樣選擇或行動。 | W |
| remorse／懊悔 | 後悔且感到自責或有過錯。 | P 組合（sadness＋disgust）、**Go** |
| guilt／愧疚 | 因認為自己做錯或未盡責而難受。 | P 組合（joy＋fear）、W、H、ED（guilty） |
| shame／羞愧 | 對自身作負面評價；不只是尷尬較強。 | P 組合（fear＋disgust）、W、H、ED（ashamed） |
| embarrassment／尷尬 | 因社交失誤、被注視或難為情而不自在。 | **Go**、H、ED（embarrassed） |
| awkwardness／不自在 | 在社交情境中感到彆扭、不自然。 | H |
| annoyance／煩躁 | 較輕的生氣或不耐。 | **Go**、H、ED（annoyed） |
| hate／憎恨 | 對特定對象有強烈敵意，可能伴隨厭惡。 | W |
| envy／羨妒 | 比較他人優勢而感到不舒服。 | H |
| jealousy／嫉妒、吃醋 | 擔心重視的關係或關注被取代；英文用法可與 envy 重疊。 | ED（jealous） |
| contempt／輕蔑 | 看低、鄙視或不屑某人。 | E（後增）、P 組合（disgust＋anger）、W、H |
| disapproval／不贊同（否定） | 對某事持負面評價；純事實否定不算。 | **Go**、H |
| sarcasm／反諷、挖苦 | 以反話或嘲弄方式表達，情緒未必固定。 | H |

上表未納入中性：SemEval、GEW、GoEmotions 各有「無情緒／其他／中性」選項。本分類另以 unknown 表示「難以判斷／資訊不足」，與中性分開；[分類表](taxonomy-fine.md)列出目前採用的標籤與判讀界線。

## 補充來源

針對新增分類另行查核的來源列於此處，不計入上方七套來源的詞彙數量。

| 詞彙 | 意義／界線 | 來源 |
| --- | --- | --- |
| helplessness／無助、無力感 | 感到自身無力應對或改變處境。 | [MAFW（Liu 等人，2022）](https://arxiv.org/abs/2208.00847) |

MAFW 將 helplessness 列為獨立類別，標註對象為影音，文字描述由標註者觀看影片後撰寫。這是分類來源依據，不直接證明一般對話的純文本標註穩定性。無助經驗的研究與本專案採用理由見[討論紀錄](taxonomy-fine-discussion.md#helplessness無助無力感)。
