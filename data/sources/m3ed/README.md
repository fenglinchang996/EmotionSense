# M3ED

M3ED 收錄 56 部華語影集的對話，包含發話文字、說話者、時間資訊與情緒標註。來源作品見 `raw/splitInfo/movie_list_total.txt`。

`raw/` 保留以下來源檔案：

| 檔案 | 內容 |
| --- | --- |
| `annotation.json` | 以影集、對話分層，包含 `SpeakerInfo` 與 `Dialog`；話語含 `Text`、`Speaker`、時間及 `EmoAnnotation`。 |
| `relation_annotation_release.json` | 對話對應的集數與起訖時間。 |
| `splitInfo/movie_list_*.txt` | train、val、test 與 total 的來源名單。 |
| `README.md` | 上游說明。 |

下載來源與檔案校驗值見 [source.json](source.json)。
