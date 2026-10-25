"""Shared HTTP, rate-limit, and raw-response storage for source crawlers."""

from __future__ import annotations

import hashlib
import json
import os
import time
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import HTTPRedirectHandler, Request, build_opener
from urllib.robotparser import RobotFileParser


USER_AGENT = "EmotionSenseTextResearch/0.1 (small public-page sample)"
MAX_BYTES = 3_000_000


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, request, fp, code, message, headers, newurl):
        return None


class CrawlError(Exception):
    def __init__(self, message: str, status_code: int | None = None):
        super().__init__(message)
        self.status_code = status_code


class Client:
    def __init__(self, host: str, delay: float):
        self.host = host
        self.delay = max(delay, 1.0)
        self.next_request = 0.0
        self.opener = build_opener(NoRedirect)
        self.robots: RobotFileParser | None = None

    def fetch(self, url: str, *, check_robots: bool = True) -> tuple[bytes, dict, str]:
        parsed = urlparse(url)
        if parsed.scheme != "https" or parsed.netloc != self.host:
            raise CrawlError(f"URL is outside the allowed host: {url}")
        if check_robots and self.robots and not self.robots.can_fetch(USER_AGENT, url):
            raise CrawlError(f"robots.txt disallows: {url}")
        pause = self.next_request - time.monotonic()
        if pause > 0:
            time.sleep(pause)
        self.next_request = time.monotonic() + self.delay
        request = Request(url, headers={"User-Agent": USER_AGENT, "Accept": "text/html, text/markdown, application/xml"})
        try:
            with self.opener.open(request, timeout=20) as response:
                if response.status != 200:
                    raise CrawlError(f"HTTP {response.status} at {url}; stopped without retry", response.status)
                body = response.read(MAX_BYTES + 1)
                if len(body) > MAX_BYTES:
                    raise CrawlError(f"Response exceeds {MAX_BYTES} bytes: {url}")
                return body, {
                    "url": url,
                    "sha256": hashlib.sha256(body).hexdigest(),
                }, response.headers.get("Content-Type", "")
        except HTTPError as exc:
            raise CrawlError(f"HTTP {exc.code} at {url}; stopped without retry", exc.code) from exc
        except URLError as exc:
            raise CrawlError(f"Request failed at {url}: {exc.reason}") from exc
        except OSError as exc:
            raise CrawlError(f"Request failed at {url}: {exc}") from exc

    def load_robots(self, root: Path) -> str:
        url = f"https://{self.host}/robots.txt"
        try:
            body, meta, _ = self.fetch(url, check_robots=False)
        except CrawlError as exc:
            if exc.status_code != 404:
                raise
            return "robots.txt returned 404"
        save(root / "robots.txt", body, meta)
        text = body.decode("utf-8", "replace")
        self.robots = RobotFileParser()
        self.robots.parse(text.splitlines())
        return "ai-train=no" if "ai-train=no" in text.lower() else "no ai-train signal found"


def save(path: Path, body: bytes, meta: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".part")
    temporary.write_bytes(body)
    os.replace(temporary, path)
    sidecar = path.with_suffix(path.suffix + ".json")
    temporary = sidecar.with_suffix(sidecar.suffix + ".part")
    temporary.write_text(
        json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    os.replace(temporary, sidecar)


def get_or_fetch(
    client: Client, url: str, path: Path, *, required: bytes | None = None,
    content_type: str | None = None, refresh: bool = False, **extra: str,
) -> bytes:
    if path.exists() and not refresh:
        sidecar = path.with_suffix(path.suffix + ".json")
        if extra and sidecar.exists():
            meta = json.loads(sidecar.read_text(encoding="utf-8"))
            meta.update(extra)
            sidecar.write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        body = path.read_bytes()
        if required and required not in body:
            raise CrawlError(f"Cached page lacks expected content: {path}")
        return body
    body, meta, received_type = client.fetch(url)
    if content_type and not received_type.startswith(content_type):
        raise CrawlError(f"Unexpected Content-Type at {url}: {received_type}")
    if required and required not in body:
        raise CrawlError(f"Page lacks expected content: {url}")
    meta.update(extra)
    save(path, body, meta)
    print(f"saved {path} ({len(body)} bytes)")
    return body


def load_skipped(path: Path) -> set[str]:
    return set(path.read_text(encoding="utf-8").splitlines()) if path.exists() else set()


def record_skip(path: Path, url: str, skipped: set[str]) -> None:
    if url not in skipped:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a", encoding="utf-8") as output:
            output.write(url + "\n")
        skipped.add(url)
