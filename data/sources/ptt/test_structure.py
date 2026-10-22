"""Focused checks for PTT article extraction and footer exclusion."""

import json
import tempfile
import unittest
from pathlib import Path

from data.sources.ptt.crawl import ptt_entries
from data.sources.ptt.structure import excluded_title, parse_article, parse_file


HTML = '''<div id="main-content">
<div class="article-metaline"><span class="article-meta-tag">作者</span><span class="article-meta-value">writer (暱稱)</span></div>
<div class="article-metaline-right"><span class="article-meta-tag">看板</span><span class="article-meta-value">Diary</span></div>
<div class="article-metaline"><span class="article-meta-tag">標題</span><span class="article-meta-value">今天 &amp; 明天</span></div>
<div class="article-metaline"><span class="article-meta-tag">時間</span><span class="article-meta-value">Tue Oct 20 12:00:00 2026</span></div>
第一句 &amp; 第二句。<br>下一行。
<span class="f2">※ 引述《other》之銘言：</span><span class="f6">: 舊文仍保留</span>
--
<span class="f2">※ 發信站: 批踢踢實業坊(ptt.cc), 來自: 192.0.2.1</span>
<div class="push"><span class="push-tag">推 </span><span class="push-userid">reader</span><span class="push-content">: 同意 &amp; 謝謝</span><span class="push-ipdatetime"> 127.0.0.1 10/20 12:01</span></div>
<div class="push"><span class="push-tag">噓 </span><span class="push-userid">another</span><span class="push-content">: 不同意</span><span class="push-ipdatetime"> 10/20 12:02</span></div>
</div>'''


class ParsePTTTest(unittest.TestCase):
    def test_excluded_titles_match_crawler_and_offline_parser(self) -> None:
        self.assertFalse(excluded_title("今天的心情"))
        for title in ("", "Re: 今天的心情", "[公告] 看板事項", "[新聞] 標題", "Fw: 轉錄", "[代訂] 預約"):
            self.assertTrue(excluded_title(title))

    def test_listed_reply_titles_are_retained_for_raw_download(self) -> None:
        index = ''.join(
            f'<a href="/bbs/Diary/M.{number}.html">{title}</a>'
            for number, title in enumerate(("原文", "Re: 原文", " re : 原文", "RE: 原文"))
        )
        self.assertEqual(ptt_entries(index, "Diary"), [
            ("M.0", "原文"), ("M.1", "Re: 原文"),
            ("M.2", "re : 原文"), ("M.3", "RE: 原文"),
        ])
        reply = HTML.replace(">今天 &amp; 明天</span>", ">Re: 今天 &amp; 明天</span>")
        self.assertTrue(parse_article(reply, "Diary", "M.123.A.456")["is_reply"])

    def test_article_and_ordered_pushes_without_footer(self) -> None:
        result = parse_article(HTML, "Diary", "M.123.A.456")
        self.assertNotIn("source", result)
        self.assertFalse(result["is_reply"])
        self.assertEqual(result["title"], "今天 & 明天")
        self.assertEqual(result["author"], "writer (暱稱)")
        self.assertEqual(result["body"], "第一句 & 第二句。\n下一行。\n※ 引述《other》之銘言：: 舊文仍保留")
        self.assertEqual([push["tag"] for push in result["pushes"]], ["推", "噓"])
        self.assertEqual(result["pushes"][0]["content"], "同意 & 謝謝")
        self.assertEqual([push["time"] for push in result["pushes"]], ["10/20 12:01", "10/20 12:02"])
        self.assertNotIn("192.0.2.1", json.dumps(result, ensure_ascii=False))
        self.assertNotIn("127.0.0.1", json.dumps(result, ensure_ascii=False))

    def test_missing_footer_is_rejected(self) -> None:
        with self.assertRaisesRegex(ValueError, "footer missing"):
            parse_article(HTML.replace("※ 發信站", "※ 其他資訊"), "Diary", "M.123.A.456")

    def test_saved_html_uses_its_path_without_sidecar(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "Diary" / "M.123.A.456.html"
            path.parent.mkdir()
            path.write_text(HTML, encoding="utf-8")
            result = parse_file(path)
            self.assertEqual((result["board"], result["article_id"]), ("Diary", "M.123.A.456"))
            self.assertNotIn("url", result)
            self.assertNotIn("raw_sha256", result)
            other = Path(directory) / "book" / path.name
            other.parent.mkdir()
            other.write_text(HTML, encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "board/title missing or inconsistent"):
                parse_file(other)


if __name__ == "__main__":
    unittest.main()
