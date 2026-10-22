"""Extract PTT article text and pushes from saved HTML, without network access."""

from __future__ import annotations

import argparse
import json
import os
import re
from html.parser import HTMLParser
from pathlib import Path


BOARD_NAME = re.compile(r"[A-Za-z0-9_-]+")
ARTICLE_ID = re.compile(r"M\.[^/]+")
REPLY_TITLE = re.compile(r"^\s*Re\s*:", re.IGNORECASE)
EXCLUDED_PREFIXES = ("[公告]", "[新聞]", "Fw:", "[代訂]")
FOOTER = re.compile(r"(?m)^\s*※\s*(?:發信站|文章網址)\s*:")
PUSH_TIME = re.compile(r"(\d{1,2}/\d{1,2}\s+\d{2}:\d{2})\s*$")
VOID_TAGS = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr"}


def is_reply_title(title: str) -> bool:
    return bool(REPLY_TITLE.match(title))


def excluded_title(title: str) -> bool:
    return not title or is_reply_title(title) or title.startswith(EXCLUDED_PREFIXES)


class ArticleHTML(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.stack: list[tuple[str, set[str]]] = []
        self.found_main = False
        self.meta: dict[str, str] = {}
        self.meta_parts: dict[str, list[str]] | None = None
        self.push_parts: dict[str, list[str]] | None = None
        self.body_parts: list[str] = []
        self.pushes: list[dict[str, str]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attrs_dict = dict(attrs)
        classes = set((attrs_dict.get("class") or "").split())
        if not self.stack:
            if tag != "div" or attrs_dict.get("id") != "main-content":
                return
            self.found_main = True
        self.stack.append((tag, classes))
        if "article-metaline" in classes or "article-metaline-right" in classes:
            self.meta_parts = {"article-meta-tag": [], "article-meta-value": []}
        elif "push" in classes and tag == "div":
            self.push_parts = {name: [] for name in ("push-tag", "push-userid", "push-content", "push-ipdatetime")}
        if tag == "br":
            self.handle_data("\n")
        if tag in VOID_TAGS:
            self.stack.pop()

    def handle_data(self, data: str) -> None:
        if not self.stack:
            return
        if self.meta_parts is not None:
            for _, classes in reversed(self.stack):
                field = next((name for name in self.meta_parts if name in classes), None)
                if field:
                    self.meta_parts[field].append(data)
                    break
        elif self.push_parts is not None:
            for _, classes in reversed(self.stack):
                field = next((name for name in self.push_parts if name in classes), None)
                if field:
                    self.push_parts[field].append(data)
                    break
        else:
            self.body_parts.append(data)

    def handle_endtag(self, tag: str) -> None:
        if not self.stack or tag in VOID_TAGS:
            return
        opened_tag, classes = self.stack.pop()
        if opened_tag != tag:
            raise ValueError(f"Unexpected closing tag </{tag}> inside article")
        if "article-metaline" in classes or "article-metaline-right" in classes:
            assert self.meta_parts is not None
            key = "".join(self.meta_parts["article-meta-tag"]).strip()
            value = "".join(self.meta_parts["article-meta-value"]).strip()
            if key:
                self.meta[key] = value
            self.meta_parts = None
        elif "push" in classes and tag == "div":
            assert self.push_parts is not None
            parts = {key: "".join(value).strip() for key, value in self.push_parts.items()}
            time = PUSH_TIME.search(parts["push-ipdatetime"])
            self.pushes.append({
                "tag": parts["push-tag"],
                "user_id": parts["push-userid"],
                "content": re.sub(r"^:\s?", "", parts["push-content"]),
                "time": time.group(1) if time else "",
            })
            self.push_parts = None


def parse_article(html_text: str, board: str, article_id: str) -> dict:
    if not BOARD_NAME.fullmatch(board) or not ARTICLE_ID.fullmatch(article_id):
        raise ValueError(f"Invalid PTT article path: {board}/{article_id}.html")
    parser = ArticleHTML()
    parser.feed(html_text)
    if not parser.found_main or parser.stack:
        raise ValueError("PTT main-content missing or incomplete")
    if parser.meta.get("看板") != board or not parser.meta.get("標題"):
        raise ValueError("PTT article board/title missing or inconsistent")

    content = "".join(parser.body_parts).replace("\r\n", "\n").replace("\r", "\n")
    footer = FOOTER.search(content)
    if not footer:
        raise ValueError("PTT footer missing; refusing to include possible IP in body")
    body = content[:footer.start()]
    body = re.sub(r"\n--[ \t]*\n[ \t]*$", "\n", body).strip("\n")
    return {
        "board": board,
        "article_id": article_id,
        "title": parser.meta["標題"],
        "is_reply": is_reply_title(parser.meta["標題"]),
        "author": parser.meta.get("作者", ""),
        "posted_at": parser.meta.get("時間", ""),
        "body": body,
        "pushes": parser.pushes,
    }


def parse_file(path: Path) -> dict:
    if path.suffix != ".html":
        raise ValueError(f"Not a PTT article HTML file: {path}")
    return parse_article(
        path.read_text(encoding="utf-8", errors="replace"), path.parent.name, path.stem
    )


def write_record(path: Path, record: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".part")
    temporary.write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(temporary, path)


def main() -> None:
    cli = argparse.ArgumentParser(description=__doc__)
    folder = Path(__file__).resolve().parent
    cli.add_argument("--input", type=Path, default=folder / "raw")
    cli.add_argument("--out", type=Path, default=folder / "structured")
    args = cli.parse_args()
    paths = [args.input] if args.input.is_file() else sorted(args.input.glob("*/M.*.html"))
    if not paths:
        cli.error(f"No PTT article HTML found in {args.input}")
    for path in paths:
        record = parse_file(path)
        if excluded_title(record["title"]):
            print(f"skipped excluded title {path}")
            continue
        output = args.out / record["board"] / f'{record["article_id"]}.json'
        write_record(output, record)
        print(f"parsed {path} -> {output} ({len(record['pushes'])} pushes)")


if __name__ == "__main__":
    main()
