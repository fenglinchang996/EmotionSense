# 文本資料來源總表

本表彙整專案評估中的全部資料來源，涵蓋短文本、文章與對話三種語料型態。

- **可能採用**：符合至少一項語料需求，視品質與授權條件陸續導入。
- **備用**：語域較不貼近、取得受限，或已有更合適的替代來源。
- **本機狀態**：反映本機目前的下載與處理進度，實際是否納入訓練另依授權與任務設定決定。

## 可能採用

| 來源 | 語言／語域 | 型態／範圍 | 原標籤 | 本機狀態 | 適用型態 | 備註／下一步 |
| --- | --- | --- | --- | --- | --- | --- |
| [GoEmotions](https://github.com/google-research/google-research/tree/master/goemotions) | 英文 Reddit | 約 54,000 則短留言 | 27 情緒＋中性（多標籤） | **已整合**（[來源說明](sources/goemotions/README.md)） | 短文本 | 沿用官方切分與原標籤映射，作為英文短文本基準。 |
| [DailyDialog](https://aclanthology.org/I17-1099/) | 英文日常對話 | 13,118 段雙人對話，平均約 8 次發話 | 六類情緒＋no emotion（逐發話） | **已整合**（純 LLM 標註，見[來源說明](sources/dailydialog/README.md)） | 對話 | [資料卡](https://huggingface.co/datasets/li2017dailydialog/daily_dialog)標示 CC BY-NC-SA 4.0。 |
| [EmoryNLP](https://github.com/emorynlp/emotion-detection) | 英文影集《六人行》 | 897 個場景對話（清理後 782 場） | 七類情緒（逐發話） | **已整合**（純 LLM 標註，見[來源說明](sources/emorynlp/README.md)） | 對話 | 目前已排除多 speaker 與 `#ALL#` 場景；少數混句與集體 speaker 見來源說明。 |
| [Blog-1K](https://zenodo.org/records/7455623) | 英文部落格 | 20,166 篇文章，1,000 位作者 | 無 | **部分整合**（已標註 10,000 篇，見[來源說明](sources/blog1k/README.md)） | 文章 | 資料集頁標示 ISC 授權，原文為公開部落格貼文無個別商用授權，限研究／非商業使用；可視需要續跑剩餘批次。 |
| [PTT](https://www.ptt.cc/) | 臺灣繁中論壇 | 文章與回覆串（本機已抓 3,020 篇 HTML） | 無 | **已試抓與解析**（見[來源說明](sources/ptt/README.md)） | 文章、對話 | 需規劃選板、原創篩選、去識別化與使用條件，再接入序列管線。 |
| [CPED](https://github.com/scutcyr/CPED) | 簡中影劇 | 132,762 則對話發話 | 13 類情緒＋對話標註 | **已下載**（見[來源說明](sources/cped/README.md)） | 對話 | 中國大陸語域，不作臺灣繁中測試集；待接入序列管線。 |
| [EmpatheticDialogues](https://github.com/facebookresearch/EmpatheticDialogues) | 英文雙人對話 | 約 99,000 則發話、約 23,000 段對話 | 32 種情境情緒 | **已下載**（見[來源說明](sources/empathetic_dialogues/README.md)） | 對話 | 原標籤為整段情境情緒，使用時需逐句重新標註；[非商業授權](https://github.com/facebookresearch/EmpatheticDialogues/blob/main/LICENSE)。 |
| [BRIGHTER `chn`](https://huggingface.co/datasets/brighter-dataset/BRIGHTER-emotion-categories) | 簡中微博 | 8,326 則文本（含官方切分） | 六類情緒（可複選） | 未下載 | 短文本 | 部分貼文含多句，沿用原貼文為單位。 |
| [Ren-CECps](https://aclanthology.org/D09-1150/) | 中文部落格 | 35,096 句（附篇章結構） | 八類情緒與強度 | 未下載 | 短文本、文章 | 需確認語料取得管道與使用條件，按原篇切分。 |
| [Project Gutenberg](https://www.gutenberg.org/policy/robot_access.html) | 英文文學（偏舊） | 長篇小說、散文、詩詞 | 無 | 未下載 | 文章 | 按作品挑選並保留章節，評估時與當代口語分開看。 |
| [MovieNet](https://movienet.github.io/) | 英文電影劇本／字幕 | 479 份劇本、815 份字幕 | 無 | 未下載 | 文章、對話 | 釋出文字以英文為主；引入前需核對劇本與字幕對應、角色與句界。 |
| [Multi-Session Chat](https://parl.ai/projects/msc/) | 英文自然對話 | 跨 session 的真人對話 | 無 | 未下載 | 對話 | 保留完整 session 與說話者，需逐發話標註。 |
| [ConvoKit `movie-corpus`](https://convokit.cornell.edu/documentation/movie.html) | 英文電影對話 | 電影對白與對話鏈 | 無 | 未下載 | 對話 | 導入前需確認場景邊界與角色，避免串接不相鄰台詞。 |
| [巴哈姆特](https://forum.gamer.com.tw/guide.php) | 臺灣繁中論壇 | 主題、文章與回覆 | 無 | 未下載 | 文章、對話 | 按板區試取完整討論串，留意年齡分級、原創性與使用條件。 |
| [中研院臺灣華語會話](https://tmc.ling.sinica.edu.tw/corpus_list_en/)／[TalkBank 臺灣華語](https://talkbank.org/ca/access/TaiwanMandarin.html) | 臺灣華語口語 | 自然對話逐字稿 | 無 | 未下載 | 對話 | 需核對完整轉寫、說話者標記與申請／註冊條件。 |

## 備用

| 來源 | 語言／語域 | 型態／範圍 | 原標籤 | 本機狀態 | 適用型態 | 備註／啟用條件 |
| --- | --- | --- | --- | --- | --- | --- |
| [SMP2020-EWECT](https://smp2020ewect.github.io/) | 簡中微博 | 通用訓練集 27,768 則 | 六類互斥情緒 | 未下載 | 短文本 | 缺厭惡類且貼文常含多句，僅作粗類補充基準。 |
| [MPDD](https://github.com/ntunlplab/Dialogue-MPDD) | 繁體呈現的中國陸劇 | 25,548 則發話 | 七類情緒＋關係標註 | 未下載 | 對話 | 非臺灣語域且公開檔缺作品 ID，授權待核對。 |
| [MELD](https://github.com/declare-lab/MELD) | 英文影集《六人行》 | 13,708 則發話 | 七類情緒 | 未下載 | 對話 | 與 EmoryNLP 來源重疊，暫不導入。 |
| [M3ED](https://github.com/AIM3-RUC/RUCM3ED) | 簡中影集 | 24,449 則發話（附場景與時間碼） | 七類主情緒＋多重情緒 | 未下載 | 對話 | 與 CPED 部分作品重疊，且原標註依賴影音畫面。 |
| [LCCC-base／large](https://github.com/thu-coai/CDial-GPT) | 簡中短對話 | 微博等來源 | 無 | 未下載 | 對話 | 對話輪次較短、來源混雜，科研授權待核對。 |
| [MagicData-RAMC](https://www.openslr.org/123/)／[CS-Dialogue](https://huggingface.co/datasets/BAAI/CS-Dialogue) | 中國大陸華語對話 | 長會話逐字稿 | 無 | 未下載 | 對話 | 需核對轉寫品質與使用授權，並逐句標註。 |
| [ASCEND](https://huggingface.co/datasets/CAiRE/ASCEND) | 香港華語／英語口語 | 約 10.62 小時自然對話 | 無 | 未下載 | 對話 | 片段偏短，需重組場次與說話者。 |
| [中研院平衡語料庫](https://asbc.iis.sinica.edu.tw/index_readme.htm) | 繁中（偏舊） | 多文類篇章 | 無 | 未下載 | 文章 | 完整語料需申請，先評估文類與年代適用性。 |
| [中文維基文庫](https://zh.wikisource.org/zh-hant/Wikisource) | 繁體、來源多樣 | 小說與詩詞等完整作品 | 無 | 未下載 | 文章 | 需逐作品核對原語、年代與著作權。 |
| [立法院國是論壇](https://data.ly.gov.tw/getds.action?id=7) | 臺灣繁中正式發言 | 長段公共議題發言 | 無 | 未下載 | 文章 | 屬正式語域、情緒密度較低，先少量抽看。 |
| [mC4 `zh`／c4-zhtw](https://huggingface.co/datasets/lianghsun/c4-zhtw) | 中文網頁（後者繁體） | 大量網頁文字 | 無 | 未下載 | 文章 | 雜訊與語域混雜，僅作缺口補充。 |
| [FormosaSpeech](https://huggingface.co/datasets/MediaTek-Research/formosaspeech) | 繁中轉寫 | 約 6,234 段新聞與文學摘段 | 無 | 未下載 | 文章 | 多為摘段且缺完整篇章，需逐項核對原文權利。 |
| [tw-novel-1.1B／tw-kid-story-0.26M](https://huggingface.co/datasets/lianghsun/tw-novel-1.1B) | 繁體小說／童話 | 章節切片與短篇故事 | 無 | 未下載 | 文章 | 混有簡轉繁且來源與權利難以追溯，暫不採用。 |
| [Wesnoth 戰役](https://github.com/wesnoth/wesnoth/tree/master/data/campaigns) | 英文遊戲敘事 | 分支劇情與角色台詞 | 無 | 未下載 | 文章、對話 | 需解析 `.cfg` 並保留分支，與自然文本分開評估。 |
| [Mobile01](https://www.mobile01.com/forumlist.php?f=25) | 臺灣繁中論壇 | 主題與回覆 | 無 | 未下載 | 文章、對話 | 試取遇 403，待存取與使用條件明確後再評估。 |
| [方格子 vocus](https://vocus.cc/llms.txt) | 臺灣繁中長文 | 文章、散文與評論 | 無 | 未下載 | 文章 | [robots.txt](https://vocus.cc/robots.txt) 標示 `ai-train=no`，未授權前不納入。 |
| [魔鏡歌詞網](https://mojigeci.com/terms) | 中文歌詞 | 歌詞與行節 | 無 | 未下載 | 文章 | 網站條款未允許批量訓練，暫不收集。 |

## 資料入口與取得工具

以下為尋找或抓取資料的管道，找到具體資料集或作品後再納入上表評估：

| 入口／工具 | 用途 |
| --- | --- |
| [OpenDataLab](https://opendatalab.com/) | 搜尋資料集與下載管道 |
| [政府資料開放平臺](https://data.gov.tw/)／[臺灣主權 AI 訓練語料庫](https://taic.moda.gov.tw/datasets) | 尋找臺灣篇章、訪談與逐字稿（逐項核對原文與授權） |
| [ConvoKit 資料集目錄](https://convokit.cornell.edu/datasets.html) | 尋找具說話者與回覆結構的對話語料（其中 `movie-corpus` 已列於上表） |
| [Threads 官方 API](https://www.postman.com/meta/threads/request/m9j4i2x/search-for-threads-posts)／[OpenSubtitles API](https://ai.opensubtitles.com/docs)／[YouTube 字幕 API](https://developers.google.com/youtube/data/reference/rest/v3/captions/download?hl=en) | 取得貼文或字幕的 API 管道（需確認權限與原文完整性） |
| [The Guardian Open Platform](https://open-platform.theguardian.com/access/)／[中央社 RSS](https://www.cna.com.tw/about/rss.aspx) | 取得新聞報導（僅有標題或前言時不採用） |
| [MediaWiki API](https://www.mediawiki.org/wiki/API%3AGet_the_contents_of_a_page/en)／[Ren’Py 格式說明](https://www.renpy.org/doc/html/quickstart.html) | 抓取維基文庫作品與解析特定遊戲劇本的工具文件 |
