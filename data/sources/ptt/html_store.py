"""Cache PTT HTML without per-file metadata sidecars."""

import os
from pathlib import Path

from data.common.http import Client, CrawlError


def get_or_fetch_html(
    client: Client, url: str, path: Path, *, required: bytes, refresh: bool = False,
) -> bytes:
    if path.exists() and not refresh:
        body = path.read_bytes()
    else:
        body, _, content_type = client.fetch(url)
        if not content_type.startswith("text/html"):
            raise CrawlError(f"Unexpected Content-Type at {url}: {content_type}")
        if required not in body:
            raise CrawlError(f"Page lacks expected content: {url}")
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary = path.with_suffix(path.suffix + ".part")
        temporary.write_bytes(body)
        os.replace(temporary, path)
        print(f"saved {path} ({len(body)} bytes)")
    if required not in body:
        raise CrawlError(f"Cached page lacks expected content: {path}")
    return body
