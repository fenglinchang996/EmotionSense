import json
from collections.abc import Iterable
from hashlib import file_digest, sha256
from pathlib import Path


def file_sha256(path: Path) -> str:
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def jsonl_sha256(items: Iterable[object]) -> str:
    digest = sha256()

    for item in items:
        encoded = json.dumps(
            item,
            ensure_ascii=False,
            separators=(",", ":"),
        ).encode("utf-8")
        digest.update(encoded)
        digest.update(b"\n")

    return digest.hexdigest()
