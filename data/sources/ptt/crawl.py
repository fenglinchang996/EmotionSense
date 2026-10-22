"""Crawl numbered PTT pages and track page/article progress in one manifest."""

from __future__ import annotations

import argparse
import html
import re
import sys
from pathlib import Path

from data.common.http import Client, CrawlError
from data.sources.ptt import manifest as progress
from data.sources.ptt.html_store import get_or_fetch_html
from data.sources.ptt.structure import excluded_title, parse_file, write_record

HOST = "https://www.ptt.cc"
def ptt_entries(page: str, board: str) -> list[tuple[str, str]]:
    pattern = re.compile(rf'<a href="/bbs/{re.escape(board)}/(M\.[^"/]+)\.html">([^<]*)</a>')
    return [(article_id, html.unescape(title).strip()) for article_id, title in pattern.findall(page)]


def ptt_previous(page: str, board: str) -> str | None:
    match = re.search(
        rf'<a[^>]+href="(/bbs/{re.escape(board)}/index\d+\.html)"[^>]*>\s*(?:&lsaquo;|‹)\s*上頁',
        page,
    )
    return f"{HOST}{match.group(1)}" if match else None


def initialize_board(client: Client, board: str, manifest: dict, manifest_path: Path) -> dict:
    boards = manifest["boards"]
    if board in boards:
        return boards[board]
    url = f"{HOST}/bbs/{board}/index.html"
    body, _, content_type = client.fetch(url)
    if not content_type.startswith("text/html") or b'class="r-ent"' not in body:
        raise CrawlError(f"Unexpected PTT index response: {url}")
    page = body.decode("utf-8", "replace")
    previous = ptt_previous(page, board)
    if previous:
        seed_page = int(re.search(r"/index(\d+)\.html$", previous).group(1)) + 1
    elif re.search(rf'/bbs/{re.escape(board)}/index1\.html', page):
        seed_page = 1
    else:
        raise CrawlError(f"Cannot determine numbered page from {url}")
    boards[board] = {
        "pages": {
            str(seed_page): {"fetched_at": None, "status": "partial", "articles": {}}
        }
    }
    progress.save(manifest_path, manifest)
    return boards[board]


def process_article(
    client: Client, args: argparse.Namespace, board: str, article_id: str,
) -> tuple[str, str | None, bool]:
    raw_path = args.out / board / f"{article_id}.html"
    parsed_path = args.parsed_out / board / f"{article_id}.json"
    if parsed_path.exists() and raw_path.exists():
        return "structured", None, False
    url = f"{HOST}/bbs/{board}/{article_id}.html"
    fetched = False
    fetched_at = None
    try:
        fetched = not raw_path.exists()
        get_or_fetch_html(client, url, raw_path, required=b'id="main-content"')
        if fetched:
            fetched_at = progress.fetched_at()
        record = parse_file(raw_path)
        if excluded_title(record["title"]):
            return "excluded", fetched_at, fetched
        write_record(parsed_path, record)
        print(f"  {board}: {record['title']} — {url}")
        return "structured", fetched_at, fetched
    except CrawlError as exc:
        if exc.status_code in (403, 429):
            raise
        if exc.status_code in (404, 410):
            print(f"  unavailable article: {url} — {exc}", file=sys.stderr)
            return "unavailable", fetched_at, fetched_at is not None
        print(f"  skipped article: {url} — {exc}", file=sys.stderr)
    except (OSError, ValueError) as exc:
        print(f"  skipped article: {url} — {exc}", file=sys.stderr)
    return ("raw_only" if raw_path.exists() else "failed"), fetched_at, fetched_at is not None


def process_page(
    client: Client, args: argparse.Namespace, board: str, board_state: dict,
    manifest: dict, manifest_path: Path, number: int, *, refresh: bool,
    retry_failed: bool = False,
) -> int:
    url = f"{HOST}/bbs/{board}/index{number}.html"
    path = args.state_out / board / f"index{number}.html"
    fetched = refresh or not path.exists()
    body = get_or_fetch_html(client, url, path, required=b'class="r-ent"', refresh=refresh)
    entries = ptt_entries(body.decode("utf-8", "replace"), board)
    pages = board_state["pages"]
    page = pages.setdefault(str(number), {"fetched_at": None, "status": "partial", "articles": {}})
    if fetched:
        page["fetched_at"] = progress.fetched_at()
    for article_id, _ in entries:
        page["articles"].setdefault(article_id, {"fetched_at": None, "status": "pending"})
    if retry_failed:
        for article in page["articles"].values():
            if article["status"] in ("failed", "raw_only"):
                article["status"] = "pending"
    for article_id, article in page["articles"].items():
        raw_path = args.out / board / f"{article_id}.html"
        if article["status"] == "excluded" and not raw_path.exists():
            article["status"] = "pending"
        if article["status"] == "structured" and (
            not raw_path.exists() or not (args.parsed_out / board / f"{article_id}.json").exists()
        ):
            article["status"] = "pending"
    page["status"] = "partial"
    progress.save(manifest_path, manifest)

    saved = 0
    for article_id, article in reversed(list(page["articles"].items())):
        if article["status"] != "pending":
            continue
        status, fetched_at, newly_downloaded = process_article(client, args, board, article_id)
        article["status"] = status
        if fetched_at:
            article["fetched_at"] = fetched_at
        progress.save(manifest_path, manifest)
        saved += newly_downloaded
    page["status"] = "partial" if any(a["status"] == "pending" for a in page["articles"].values()) else "complete"
    progress.save(manifest_path, manifest)
    return saved


def crawl_board(client: Client, args: argparse.Namespace, board: str, manifest: dict, manifest_path: Path) -> int:
    board_state = initialize_board(client, board, manifest, manifest_path)
    if args.page is not None:
        return process_page(
            client, args, board, board_state, manifest, manifest_path,
            args.page, refresh=True, retry_failed=args.retry_failed,
        )
    saved = 0
    if args.direction == "older":
        for _ in range(args.pages):
            number = progress.older_page(board_state)
            if number is None:
                break
            saved += process_page(
                client, args, board, board_state, manifest, manifest_path,
                number, refresh=False,
            )
    else:
        number = progress.newer_page(board_state)
        highest_known = max(map(int, board_state["pages"]))
        for _ in range(args.pages):
            try:
                saved += process_page(
                    client, args, board, board_state, manifest, manifest_path,
                    number, refresh=True,
                )
            except CrawlError as exc:
                if exc.status_code == 404 and number > highest_known:
                    break
                raise
            if board_state["pages"][str(number)]["status"] == "partial":
                break
            number += 1
    return saved


def crawl_ptt(args: argparse.Namespace) -> None:
    client = Client("www.ptt.cc", args.delay)
    print(f"PTT policy: {client.load_robots(args.state_out)}")
    manifest_path = args.state_out.parent / "crawl-manifest.json"
    manifest = progress.load(manifest_path)
    for board in args.board:
        if not re.fullmatch(r"[A-Za-z0-9_-]+", board):
            raise CrawlError(f"Invalid board name: {board}")
        saved = crawl_board(client, args, board, manifest, manifest_path)
        print(f"PTT {board}: {saved} new article HTML file(s); progress saved in {manifest_path}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    folder = Path(__file__).resolve().parent
    parser.add_argument("--out", type=Path, default=folder / "raw")
    parser.add_argument("--state-out", type=Path, default=folder / "state", help="Page HTML directory")
    parser.add_argument("--delay", type=float, default=1.2, help="Seconds between requests to the same host; minimum 1")
    parser.add_argument("--board", action="append", default=None, help="Public board; repeat for multiple boards")
    parser.add_argument("--direction", choices=("older", "newer"), default="older", help="Continue older articles or check for new posts")
    parser.add_argument("--pages", type=int, default=1, help="Numbered pages per board per run; maximum 100")
    parser.add_argument("--page", type=int, help="Refresh one numbered page instead of following the crawl direction")
    parser.add_argument("--retry-failed", action="store_true", help="Retry failed/raw-only articles on --page")
    parser.add_argument("--parsed-out", type=Path, default=folder / "structured", help="Parsed article JSON directory")
    args = parser.parse_args()
    if not 1 <= args.pages <= 100:
        parser.error("--pages must be between 1 and 100")
    if args.page is not None and args.page < 1:
        parser.error("--page must be a positive page number")
    if args.retry_failed and args.page is None:
        parser.error("--retry-failed requires --page")
    args.board = args.board or ["Diary"]
    try:
        crawl_ptt(args)
    except CrawlError as exc:
        print(f"Stopped: {exc}", file=sys.stderr)
        raise SystemExit(1) from exc


if __name__ == "__main__":
    main()
