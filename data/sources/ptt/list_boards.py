"""List public PTT boards from the official category tree, with cached pages."""

from __future__ import annotations

import csv
import os
from collections import deque
from datetime import date
from html.parser import HTMLParser
from pathlib import Path

from data.common.http import Client
from data.sources.ptt.html_store import get_or_fetch_html

ROOT = Path(__file__).resolve().parent
HOST = "https://www.ptt.cc"


class CategoryPage(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.items: list[dict[str, str]] = []
        self.item: dict[str, str] | None = None
        self.field: str | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        values = dict(attrs)
        if tag == "a" and "board" in (values.get("class") or "").split():
            self.item = {
                "href": values.get("href") or "",
                "name": "",
                "class": "",
                "title": "",
            }
        elif tag == "div" and self.item is not None:
            self.field = {
                "board-name": "name",
                "board-class": "class",
                "board-title": "title",
            }.get(values.get("class"))

    def handle_data(self, data: str) -> None:
        if self.item is not None and self.field:
            self.item[self.field] += data

    def handle_endtag(self, tag: str) -> None:
        if tag == "div":
            self.field = None
        elif tag == "a" and self.item is not None:
            self.items.append(
                {key: " ".join(value.split()) for key, value in self.item.items()}
            )
            self.item = None


def label(title: str, name: str) -> str:
    return title.lstrip("Σ ").split("→", 1)[0].split(" ", 1)[0].strip() or name


def read_page(client: Client, category_id: str) -> list[dict[str, str]]:
    path = ROOT / "state" / "catalog" / f"{category_id}.html"
    body = get_or_fetch_html(
        client, f"{HOST}/cls/{category_id}", path,
        required=b'class="b-list-container',
    )
    page = CategoryPage()
    page.feed(body.decode("utf-8", "replace"))
    return page.items


def write_csv(path: Path, fields: list[str], rows: list[dict[str, str]]) -> None:
    temporary = path.with_suffix(path.suffix + ".part")
    with temporary.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    os.replace(temporary, path)


def main() -> None:
    client = Client("www.ptt.cc", 1.2)
    print("PTT policy:", client.load_robots(ROOT / "state"), flush=True)
    queue = deque([("1", (), "")])
    seen: set[str] = set()
    categories: list[dict[str, str]] = []
    boards: dict[str, dict[str, str | set[str]]] = {}

    while queue:
        category_id, path, parent_id = queue.popleft()
        if category_id in seen:
            continue
        items = read_page(client, category_id)
        seen.add(category_id)
        categories.append(
            {
                "id": category_id,
                "parent_id": parent_id,
                "category_path": " / ".join(path),
                "url": f"{HOST}/cls/{category_id}",
            }
        )
        for item in items:
            href = item["href"]
            if href.startswith("/cls/") and href[5:].isdigit():
                queue.append(
                    (
                        href[5:],
                        path + (label(item["title"], item["name"]),),
                        category_id,
                    )
                )
            elif href.startswith("/bbs/") and href.endswith("/index.html"):
                name = href.split("/")[2]
                board = boards.setdefault(
                    name,
                    {
                        "board": name,
                        "board_class": item["class"],
                        "description": item["title"],
                        "url": HOST + href,
                        "categories": set(),
                    },
                )
                board["categories"].add(" / ".join(path))
        if len(seen) % 25 == 0:
            print(
                f"{len(seen)} categories; {len(boards)} boards; {len(queue)} queued",
                flush=True,
            )

    board_rows = [
        {
            **{key: value for key, value in board.items() if key != "categories"},
            "categories": " | ".join(sorted(board["categories"])),
        }
        for board in boards.values()
    ]
    board_rows.sort(key=lambda row: row["board"].casefold())
    categories.sort(key=lambda row: int(row["id"]))
    write_csv(
        ROOT / "boards.csv",
        ["board", "board_class", "description", "categories", "url"],
        board_rows,
    )
    write_csv(
        ROOT / "categories.csv", ["id", "parent_id", "category_path", "url"], categories
    )
    print(
        f"Complete {date.today()}: {len(categories)} categories, {len(board_rows)} boards",
        flush=True,
    )


if __name__ == "__main__":
    main()
