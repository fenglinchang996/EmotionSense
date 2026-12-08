# EmoryNLP

來源與下載資訊見 [source.json](source.json)，標註操作見[共用標註流程](../../annotation/README.md)。

## 已知 speaker 問題

目前 [extract.py](extract.py) 會排除含多個 `speakers` 或 `#ALL#` 的整個 scene，但仍有以下情況留在 prepared。

### 文字混入其他 speaker

確認有 2 句，分布在 2 個 scene。原始 `speakers` 只有一人，但 `transcript` 混入另一人的發話：

| 原始 utterance_id | speakers | 情境與混入內容 |
|---|---|---|
| `s01_e09_c03_u003` | `Ross Geller` | Ross 說自己來取回頭骨，句尾卻接上 Susan 請他進門的 `Susan: Come in.`。下一句 Ross 的 `Thanks.` 是回應 Susan。 |
| `s02_e15_c01_u008` | `Joey Tribbiani` | Joey 用 `I know.` 回應 Chandler 的恭喜，後面接上 `chandler: Now we can finally watch Green Acres the way it was meant to be seen.`，已換成 Chandler 發話。 |

這是依文字中明確的 speaker 標記確認的案例，不代表已辨識所有沒有標記的混句。

### 集體 speaker 名稱

以下名稱各自在 `speakers` 中只佔一個元素，因此不會直接被上述規則排除。表中的情境已回查原始資料，發話數不是 scene 數。

| Speaker | 原始發話數 | prepared 保留數 | 觀察到的情境與例子 |
|---|---:|---:|---|
| `Both` | 8 | 8 | 兩人共同打招呼、感嘆、回答或唱歌。例如 `s01_e04_c15_u005` 的 `Hey, buddy.`、`s04_e17_c13_u014` 的 `Three.`、`s02_e17_c04_u015` 的 `Baywatch!!`，以及 `s04_e19_c08_u004`、`u008` 的合唱。名稱沒有指明是哪兩人。 |
| `Guys` | 2 | 1 | 一群人的共同反應：`s01_e12_c08_u012` 的 `Oooooo....`、`s02_e22_c07_u015` 的 `No no no.`。前者所在 scene 已被現行規則排除。 |
| `The Guys` | 4 | 3 | `s03_e09_c01` 中眾人一起喊 `Yes!`、回應 `We will.`；另有 `s03_e24_c02_u008` 的 `Pete?!` 與 `s04_e22_c13_u013` 的 `Yeah!`。`Pete?!` 所在 scene 已被排除。 |
| `The Whole Party` | 1 | 1 | `s01_e17_c04_u008` 中派對眾人喊 `SURPRISE!!!`，接著 Ross 抱怨被嚇到。 |
| `Phoebe's Friends` | 1 | 1 | 同一個 `s01_e17_c04`，Phoebe 到場後，朋友們在 `u024` 再喊 `Surprise!`。同場景使用了另一個集體名稱，沒有提供兩組成員的對應關係。 |
| `Her Friends` | 1 | 1 | `s03_e06_c16_u011` 中，Rachel 提到 Barry 後，朋友們一起發出 `Awwww!!`。 |
| `Joey's Sisters` | 1 | 1 | `s03_e11_c10_u009` 中，Joey 的姊妹共同招呼 `Hey, Chandler!`。 |
| `Kids` | 1 | 0 | `s02_e12_c05_u003` 中孩子們一起發出 `Ooohhh.`，Phoebe 接著回應 `I know.`。該 scene 已被排除。 |
| `Quartet` | 5 | 5 | 四重唱的歌詞。`s03_e12_c07` 唱新工作祝賀及男友 Ross 的支持，`s03_e12_c16` 則唱貶低對方的歌詞，例如 `You are just a buttmunch.`。另有個別聲部 `The Bass Barber` 發話，集體與個人並存。 |

這些名稱共涉及原始資料的 24 句、18 個 scene，其中 prepared 保留 21 句、15 個 scene。

評估時需區分共同短句、集體反應與合唱歌詞。集體名稱雖可作為一個發話來源，卻不等同單一人物，也沒有表達其成員與同場景個別 speaker 的重疊關係。尤其合唱中的情緒文字，還需要區分歌詞內容與演唱者自身感受。

### 同一人使用不同 speaker 名稱

`s03_e20_c04_u007` 的 speaker 是 `Woman`，但發話內容為 `Hi, oh, I'm Lauren, Kate's understudy.`；從 `u009` 起改用 `Lauren`，接續同一段自我介紹與交談。現行流程保留原始名稱，因此同一人在同一 scene 會被當成兩個 speaker。這是抽查確認的案例，尚未全面統計此類別名問題。

### 影響範圍

文字混句與集體名稱在 `s02_e15_c01` 重疊，prepared 合計涉及 16 個 scene。上述 `Woman`／`Lauren` 是另外一個 scene，不包含在這個數字內。

## 處理決定

本輪標註接受上述影響，保留現有 prepared 與標註結果，不因這些問題重跑。

下一輪標註前，將上述情境一併納入清理與篩選評估，不預先決定保留任何集體名稱。可選擇以穩定的程式化規則修正或保留，也可能直接排除所有涉及上述問題的整個 scene。確認規則後再調整流程、重新準備資料與標註，不逐筆手動修改產物。
