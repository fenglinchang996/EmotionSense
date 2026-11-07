# 文本資料來源總表

本表是專案資料來源的**唯一清單**。語料適用類型包含短文本、長文本及多輪對話。[收集範圍](text-collection-scope.md)定義文本格式、文類與主題；[語料目錄](README.md)記錄資料存放與清洗轉換規範。

「可能採用」表示目前符合至少一項任務需求，仍須檢查品質與使用條件；「備用」表示語域較不貼近、取得有障礙，或已有更適合的來源。**本機狀態只表示資料是否已取得，不代表已決定訓練或授權已核准。**本機狀態依各來源取得與盤點結果更新；「未下載」指本機未見該來源的原始資料。

## 可能採用

| 來源 | 語言／語域 | 型態／範圍 | 原標籤 | 本機狀態 | 適用任務 | 主要限制／下一步 |
| --- | --- | --- | --- | --- | --- | --- |
| [GoEmotions](https://github.com/google-research/google-research/tree/master/goemotions) | 英文 Reddit | 約 54,000 則短留言 | 27 情緒＋中性，多標籤 | **已下載**；[來源清單](sources/goemotions/source.json)的 11 檔齊全 | 短文本 | 沿用原資料列；作英文基準，標籤映射另定。 |
| [Chinese EmoBank](https://github.com/NYCU-NLP/Chinese-EmoBank) | 繁體字，語域待核 | CVAS 約 2,600 筆單句；CVAT 為多句文本，另有詞及短語 | 正負向、喚醒度；無情緒類別 | **已下載**；[來源清單](sources/chinese_emobank/source.json)的 25 檔齊全 | 短文本（CVAS、CVAT） | 以原資料列準備短文本；公開檔筆數與編碼問題見[來源說明](sources/chinese_emobank/README.md)。詞與短語不作短文本語料。 |
| [BRIGHTER `chn`](https://huggingface.co/datasets/brighter-dataset/BRIGHTER-emotion-categories) | 簡中微博 | 8,326 則文本，已有 train／dev／test | 六類情緒可複選；皆無為中性 | 未下載 | 短文本 | 部分貼文含多句；沿用原貼文，不拆句繼承整篇標籤。 |
| [Ren-CECps](https://aclanthology.org/D09-1150/) | 中文部落格 | 論文記載 35,096 句，附篇章結構 | 八類情緒及強度 | 未下載 | 短文本、長文本 | 先確認原始語料可取得與使用條件；按原篇切分，標籤需映射。 |
| [PTT](https://www.ptt.cc/) | 臺灣繁中論壇 | 文章與回覆串；本機已有 3,020 篇原始 HTML | 無 | **已試抓**；爬取程式及結構化樣本在本機，見[來源說明](sources/ptt/README.md) | 長文本、對話（短文本可提取推文） | 需篩原創、主題、個資與使用條件；保留主文、回覆和原串關係。 |
| [Project Gutenberg](https://www.gutenberg.org/policy/robot_access.html) | 英文、偏舊 | 長篇小說、散文、詩詞 | 無 | 未下載 | 長文本 | 按作品挑選並保留章節；與當代口語分開評估。 |
| [MovieNet](https://movienet.github.io/) | 多國電影；釋出文字主要為英文 | 本機展開 479 份劇本、815 份字幕，另有影音標註 | 無逐句情緒 | **已下載並展開**；[來源說明](sources/movienet/README.md) | 長文本、對話（英文） | 片單含中國、香港、臺灣電影，但本機劇本與字幕沒有可用的中文對話文本；先核對劇本／字幕對應、角色、句界及使用條件。字幕行不等於句子。 |
| [MELD](https://github.com/declare-lab/MELD) | 英文影集 | 13,708 則對話發話 | 七類情緒 | **已下載**；train／dev／test CSV 齊全 | 對話 | 影集表演情境與純文字不同；保留說話者、對話和集數。 |
| [DailyDialog](https://aclanthology.org/I17-1099/) | 英文學習網站的日常對話 | 13,118 段雙人對話，平均約 8 次發話 | 六類情緒＋no emotion，逐發話標註；另有對話行為與主題 | 已完成 long_text 語料準備、LLM 標註與正式整合，來源整理見[來源說明](sources/dailydialog/README.md)，標註與整合見[共用流程](long_text/README.md) | 長文本序列、對話 | 可透過 basic 映射作七分類基準，匯入標註尚未逐筆覆核。[資料卡](https://huggingface.co/datasets/li2017dailydialog/daily_dialog)標示 CC BY-NC-SA 4.0。 |
| [CPED](https://github.com/scutcyr/CPED) | 簡中影劇 | 132,762 則對話發話 | 13 類情緒，另有對話標註 | **已下載**；[來源清單](sources/cped/source.json)的三個切分檔齊全 | 對話 | 中國大陸語域，不作臺灣繁中測試集；保留對話結構。 |
| [EmpatheticDialogues](https://github.com/facebookresearch/EmpatheticDialogues) | 英文對話 | 約 99,000 則發話、約 23,000 段對話 | 32 種**情境**情緒 | **已下載**；原始封裝檔齊全 | 對話 | 情境標籤不是逐句真值，使用前須重新標註；[非商業授權](https://github.com/facebookresearch/EmpatheticDialogues/blob/main/LICENSE)。 |
| [Multi-Session Chat](https://parl.ai/projects/msc/) | 英文自然對話 | 跨 session 的多輪真人對話 | 無逐句情緒 | 未下載 | 對話 | 保留完整 session 與說話者，需自行逐發話標註。 |
| [ConvoKit `movie-corpus`](https://convokit.cornell.edu/documentation/movie.html) | 英文電影對話 | 電影對白與對話鏈 | 無逐句情緒 | 未下載 | 對話 | 先檢查場景邊界、角色及劇本來源；不能把不相鄰台詞接成同一對話。 |
| [巴哈姆特](https://forum.gamer.com.tw/guide.php) | 臺灣繁中論壇 | 主題、文章與回覆 | 無 | 未下載 | 長文本、對話 | 按板區試取完整串；部分內容有年齡門檻，需檢查原創與使用條件。 |
| [中研院臺灣華語會話](https://tmc.ling.sinica.edu.tw/corpus_list_en/)／[TalkBank 臺灣華語](https://talkbank.org/ca/access/TaiwanMandarin.html) | 臺灣華語口語 | 自然對話逐字稿 | 無逐句情緒 | 未下載 | 對話 | 先核對可取得的完整轉寫、說話者與各自的申請／註冊條件。 |

## 備用

| 來源 | 語言／語域 | 型態／範圍 | 原標籤 | 本機狀態 | 適用任務 | 主要限制／啟用條件 |
| --- | --- | --- | --- | --- | --- | --- |
| [SMP2020-EWECT](https://smp2020ewect.github.io/) | 簡中微博 | 通用集訓練資料 27,768 則 | 六類互斥情緒 | 未下載 | 短文本 | 整則貼文可能含多句、缺厭惡類；僅作粗類補充基準。 |
| [MPDD](https://github.com/ntunlplab/Dialogue-MPDD) | 繁體字呈現的中國陸劇 | 25,548 則對話發話 | 七類情緒，另有關係標註 | 未下載 | 對話 | 暫不採用；非臺灣語域，公開檔缺作品 ID，使用條件待核對。 |
| [M3ED](https://github.com/AIM3-RUC/RUCM3ED) | 簡中影集 | 24,449 則發話，附場景與時間碼 | 七類主要情緒及多重情緒 | **已下載標註／文本**；[來源清單](sources/m3ed/source.json)的七檔齊全 | 對話 | 標註參考影音，純文字任務與原任務不同；使用條件待核對。 |
| [LCCC-base／large](https://github.com/thu-coai/CDial-GPT) | 簡中短對話 | 微博等來源；large 混合更多來源 | 無 | 未下載 | 對話 | 多輪較短；large 來源更混雜，難分出臺灣語域；科研使用條件待核對。 |
| [MagicData-RAMC](https://www.openslr.org/123/)／[CS-Dialogue](https://huggingface.co/datasets/BAAI/CS-Dialogue) | 中國大陸華語自然對話 | 長會話與逐發話轉寫 | 無 | 未下載 | 對話 | 需逐句標註；來源、轉寫品質和非商業／其他使用條件分別核對。 |
| [ASCEND](https://huggingface.co/datasets/CAiRE/ASCEND) | 香港華語／英語口語 | 約 10.62 小時自然對話 | 無 | 未下載 | 對話 | 片段較短，須重組場次與說話者。 |
| [中研院平衡語料庫](https://asbc.iis.sinica.edu.tw/index_readme.htm) | 繁中、較舊 | 多文類篇章 | 無 | 未下載 | 長文本 | 完整語料需申請；先比較文類與年代。 |
| [中文維基文庫](https://zh.wikisource.org/zh-hant/Wikisource) | 繁體顯示、來源多樣 | 小說與詩詞等完整作品 | 無 | 未下載 | 長文本 | 逐作品核對原語、年代與權利；繁體顯示不等於臺灣原作。 |
| [立法院國是論壇](https://data.ly.gov.tw/getds.action?id=7) | 臺灣繁中正式發言 | 長段公共議題發言 | 無 | 未下載 | 長文本 | 正式語域且情緒可能較少，先少量比較。 |
| [mC4 `zh`／c4-zhtw](https://huggingface.co/datasets/lianghsun/c4-zhtw) | 中文網頁；後者繁體 | 大量網頁文字 | 無 | 未下載 | 長文本 | 客觀文本多、網頁雜訊與語域混雜；僅補缺口。 |
| [FormosaSpeech](https://huggingface.co/datasets/MediaTek-Research/formosaspeech) | 繁中轉寫 | 約 6,234 段新聞與文學等摘段 | 無 | 未下載 | 長文本 | 多為摘段，缺完整篇章；逐項核對原文權利。 |
| [tw-novel-1.1B／tw-kid-story-0.26M](https://huggingface.co/datasets/lianghsun/tw-novel-1.1B) | 繁體小說／童話 | 章節切片與短篇故事 | 無 | 未下載 | 長文本 | 前者混有簡轉繁作品，兩者來源與權利追溯不足；暫不作訓練資料。 |
| [Wesnoth 戰役](https://github.com/wesnoth/wesnoth/tree/master/data/campaigns) | 英文遊戲敘事 | 分支劇情與角色台詞 | 無 | 未下載 | 長文本、對話 | 需解析 `.cfg`、保留分支；與自然文本分開評估。 |
| [Mobile01](https://www.mobile01.com/forumlist.php?f=25) | 臺灣繁中論壇 | 主題與回覆 | 無 | 未下載 | 長文本、對話 | 本機試取遇 403；存取與使用條件明確後再評估。 |
| [方格子 vocus](https://vocus.cc/llms.txt) | 臺灣繁中長文 | 文章、散文及評論 | 無 | **僅試抓 4 份原始檔**；見[來源說明](sources/vocus/README.md) | 長文本 | [robots.txt](https://vocus.cc/robots.txt) 標示 `ai-train=no`；未取得授權前不納入訓練。 |
| [魔鏡歌詞網](https://mojigeci.com/terms) | 中文歌詞 | 歌詞與行節 | 無 | 未下載 | 長文本 | 網站條款未提供批量訓練依據，暫不收集。 |

## 資料入口與取得工具

這些是**尋找或取得資料的入口**，不是可直接訓練的資料集；找到具體作品或資料集後，再按上表欄位評估。

| 入口／工具 | 用途 |
| --- | --- |
| [OpenDataLab](https://opendatalab.com/) | 搜尋資料集與下載管道；MovieNet 的封裝包由此取得，仍須逐包檢查。 |
| [政府資料開放平臺](https://data.gov.tw/)／[臺灣主權 AI 訓練語料庫](https://taic.moda.gov.tw/datasets) | 找臺灣篇章、訪談與逐字稿；逐項核對實際原文及授權。 |
| [ConvoKit 資料集目錄](https://convokit.cornell.edu/datasets.html) | 尋找有說話者與回覆結構的對話語料；具體 `movie-corpus` 已列於上表。 |
| [Threads 官方 API](https://www.postman.com/meta/threads/request/m9j4i2x/search-for-threads-posts)／[OpenSubtitles API](https://ai.opensubtitles.com/docs)／[YouTube 字幕 API](https://developers.google.com/youtube/data/reference/rest/v3/captions/download?hl=en) | 取得貼文或字幕的管道；先確認權限、完整原文與來源作品。 |
| [The Guardian Open Platform](https://open-platform.theguardian.com/access/)／[中央社 RSS](https://www.cna.com.tw/about/rss.aspx) | 查找報導；只有標題或前言時不當作完整篇章。 |
| [MediaWiki API](https://www.mediawiki.org/wiki/API%3AGet_the_contents_of_a_page/en)／[Ren’Py 格式說明](https://www.renpy.org/doc/html/quickstart.html) | 分別用於取得維基文庫作品及解析特定遊戲劇本；格式本身不是文本來源。 |
