"""Offline checks for numbered-page progress and PTT crawl failures."""

import argparse
import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from data.common.http import CrawlError
from data.sources.ptt.crawl import crawl_ptt, ptt_entries
from data.sources.ptt.html_store import get_or_fetch_html
from data.sources.ptt.manifest import older_page


HOST = "https://www.ptt.cc/bbs/Diary/"


def listing(*ids):
    links = ''.join(f'<a href="/bbs/Diary/{article_id}.html">文章 {article_id}</a>' for article_id in ids)
    return ('<div class="r-ent"></div>' + links).encode("utf-8")


def index_page():
    return '<div class="r-ent"></div><a href="/bbs/Diary/index2.html">&lsaquo; 上頁</a>'.encode("utf-8")


class FakeClient:
    def __init__(self, pages):
        self.pages = pages
        self.calls = []

    def load_robots(self, _root):
        return "robots.txt returned 404"

    def fetch(self, url):
        self.calls.append(url)
        result = self.pages.get(url)
        if isinstance(result, Exception):
            raise result
        if result is None:
            raise CrawlError(f"HTTP 404 at {url}", 404)
        return result, {}, "text/html"


class CrawlManifestTest(unittest.TestCase):
    def args(self, directory):
        root = Path(directory)
        return argparse.Namespace(
            out=root / "raw", state_out=root / "state", parsed_out=root / "structured",
            delay=1.2, board=["Diary"], pages=1, direction="older",
            page=None, retry_failed=False,
        )

    def manifest(self, args):
        return json.loads((args.state_out.parent / "crawl-manifest.json").read_text(encoding="utf-8"))["boards"]["Diary"]

    def test_page_limit_continues_to_next_page_without_reading_index_again(self):
        with tempfile.TemporaryDirectory() as directory:
            args = self.args(directory)
            client = FakeClient({
                HOST + "index.html": index_page(),
                HOST + "index3.html": listing("M.3", "M.4"),
                HOST + "index2.html": listing("M.1", "M.2"),
                **{HOST + f"M.{n}.html": b'<div id="main-content"></div>' for n in range(1, 5)},
            })
            with patch("data.sources.ptt.crawl.Client", return_value=client), \
                    patch("data.sources.ptt.crawl.parse_file", side_effect=lambda p: {"is_reply": False, "title": p.stem}), \
                    contextlib.redirect_stdout(io.StringIO()):
                crawl_ptt(args)
                first = self.manifest(args)
                self.assertEqual(list(first["pages"]), ["3"])
                self.assertEqual(first["pages"]["3"]["status"], "complete")
                self.assertEqual(first["pages"]["3"]["articles"]["M.4"]["status"], "structured")
                self.assertEqual(first["pages"]["3"]["articles"]["M.3"]["status"], "structured")
                self.assertEqual(set(first["pages"]["3"]["articles"]["M.3"]), {"fetched_at", "status"})
                self.assertIsNotNone(first["pages"]["3"]["fetched_at"])
                crawl_ptt(args)
            self.assertEqual(client.calls.count(HOST + "index.html"), 1)
            self.assertEqual(client.calls.count(HOST + "index3.html"), 1)
            self.assertIn("2", self.manifest(args)["pages"])
            self.assertEqual(sorted(path.suffix for path in (args.out / "Diary").iterdir()), [".html"] * 4)
            self.assertFalse((args.state_out / "Diary" / "index.html").exists())

    def test_one_page_downloads_every_article_without_article_cap(self):
        with tempfile.TemporaryDirectory() as directory:
            args = self.args(directory)
            article_ids = [f"M.{number}" for number in range(101)]
            client = FakeClient({
                HOST + "index.html": index_page(),
                HOST + "index3.html": listing(*article_ids),
                **{HOST + f"{article_id}.html": b'<div id="main-content"></div>' for article_id in article_ids},
            })
            with patch("data.sources.ptt.crawl.Client", return_value=client), \
                    patch("data.sources.ptt.crawl.parse_file", side_effect=lambda p: {"is_reply": False, "title": p.stem}), \
                    contextlib.redirect_stdout(io.StringIO()):
                crawl_ptt(args)
            self.assertEqual(len(list((args.out / "Diary").glob("*.html"))), 101)
            self.assertEqual(self.manifest(args)["pages"]["3"]["status"], "complete")
            self.assertNotIn(HOST + "index2.html", client.calls)

    def test_newer_refreshes_highest_numbered_page(self):
        with tempfile.TemporaryDirectory() as directory:
            args = self.args(directory)
            client = FakeClient({
                HOST + "index.html": index_page(),
                HOST + "index3.html": listing("M.3", "M.4"),
                **{HOST + f"M.{n}.html": b'<div id="main-content"></div>' for n in (3, 4, 5)},
            })
            with patch("data.sources.ptt.crawl.Client", return_value=client), \
                    patch("data.sources.ptt.crawl.parse_file", side_effect=lambda p: {"is_reply": False, "title": p.stem}), \
                    contextlib.redirect_stdout(io.StringIO()):
                crawl_ptt(args)
                client.pages[HOST + "index3.html"] = listing("M.3", "M.4", "M.5")
                args.direction = "newer"
                args.pages = 2
                crawl_ptt(args)
            self.assertEqual(client.calls.count(HOST + "index.html"), 1)
            self.assertEqual(client.calls.count(HOST + "index3.html"), 2)
            self.assertIn(HOST + "index4.html", client.calls)
            self.assertEqual(self.manifest(args)["pages"]["3"]["articles"]["M.5"]["status"], "structured")

    def test_missing_page_and_unavailable_article_are_recorded(self):
        self.assertEqual(older_page({"pages": {
            "4": {"status": "complete"}, "2": {"status": "complete"},
        }}), 3)
        with tempfile.TemporaryDirectory() as directory:
            args = self.args(directory)
            client = FakeClient({
                HOST + "index.html": index_page(),
                HOST + "index3.html": listing("M.4"),
            })
            with patch("data.sources.ptt.crawl.Client", return_value=client), contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                crawl_ptt(args)
            self.assertEqual(self.manifest(args)["pages"]["3"]["articles"]["M.4"]["status"], "unavailable")
            self.assertIsNone(self.manifest(args)["pages"]["3"]["articles"]["M.4"]["fetched_at"])

    def test_deleted_listing_without_link_is_skipped(self):
        page = ('<div class="r-ent"><div class="title">(本文已被刪除)</div></div>'
                '<a href="/bbs/Diary/M.4.html">還在的文章</a>')
        self.assertEqual(ptt_entries(page, "Diary"), [("M.4", "還在的文章")])

    def test_excluded_title_downloads_html_without_structuring(self):
        with tempfile.TemporaryDirectory() as directory:
            args = self.args(directory)
            client = FakeClient({
                HOST + "index.html": index_page(),
                HOST + "index3.html": (
                    '<div class="r-ent"></div><a href="/bbs/Diary/M.4.html">Re: 原文</a>'
                ).encode("utf-8"),
                HOST + "M.4.html": b'<div id="main-content"></div>',
            })
            with patch("data.sources.ptt.crawl.Client", return_value=client), \
                    patch("data.sources.ptt.crawl.parse_file", return_value={"title": "Re: 原文"}) as parse, \
                    contextlib.redirect_stdout(io.StringIO()):
                crawl_ptt(args)
                parse.assert_called_once()
            article = self.manifest(args)["pages"]["3"]["articles"]["M.4"]
            self.assertEqual(article["status"], "excluded")
            self.assertEqual(set(article), {"fetched_at", "status"})
            self.assertIsNotNone(article["fetched_at"])
            self.assertTrue((args.out / "Diary" / "M.4.html").exists())
            self.assertFalse((args.parsed_out / "Diary" / "M.4.json").exists())

    def test_rate_limit_keeps_article_pending(self):
        with tempfile.TemporaryDirectory() as directory:
            args = self.args(directory)
            client = FakeClient({
                HOST + "index.html": index_page(),
                HOST + "index3.html": listing("M.4"),
                HOST + "M.4.html": CrawlError("HTTP 429", 429),
            })
            with patch("data.sources.ptt.crawl.Client", return_value=client), contextlib.redirect_stdout(io.StringIO()):
                with self.assertRaises(CrawlError):
                    crawl_ptt(args)
            self.assertEqual(self.manifest(args)["pages"]["3"]["articles"]["M.4"]["status"], "pending")

    def test_explicit_page_can_retry_failed_article(self):
        with tempfile.TemporaryDirectory() as directory:
            args = self.args(directory)
            client = FakeClient({
                HOST + "index.html": index_page(),
                HOST + "index3.html": listing("M.4"),
                HOST + "M.4.html": CrawlError("HTTP 503", 503),
            })
            with patch("data.sources.ptt.crawl.Client", return_value=client), \
                    patch("data.sources.ptt.crawl.parse_file", side_effect=lambda p: {"is_reply": False, "title": p.stem}), \
                    contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                crawl_ptt(args)
                self.assertEqual(self.manifest(args)["pages"]["3"]["articles"]["M.4"]["status"], "failed")
                client.pages[HOST + "M.4.html"] = b'<div id="main-content"></div>'
                args.page = 3
                args.retry_failed = True
                crawl_ptt(args)
            self.assertEqual(self.manifest(args)["pages"]["3"]["articles"]["M.4"]["status"], "structured")
            self.assertEqual(client.calls.count(HOST + "index.html"), 1)

    def test_html_cache_does_not_write_sidecar(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "Diary" / "M.123.html"
            body = b'<div id="main-content"></div>'
            client = Mock()
            client.fetch.return_value = (body, {"url": HOST + "M.123.html"}, "text/html")
            for _ in range(2):
                self.assertEqual(get_or_fetch_html(client, HOST + "M.123.html", path, required=b'id="main-content"'), body)
            client.fetch.assert_called_once()
            self.assertEqual(path.read_bytes(), body)
            self.assertFalse(path.with_suffix(".html.json").exists())


if __name__ == "__main__":
    unittest.main()
