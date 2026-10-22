"""Download one source's original files without changing their contents."""

import argparse
import hashlib
import json
import urllib.request
from pathlib import Path

SOURCES = Path(__file__).resolve().parent.parent / "sources"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", help="Source folder containing source.json")
    args = parser.parse_args()
    source_dir = SOURCES / args.source
    manifest_path = source_dir / "source.json"
    if not manifest_path.is_file():
        parser.error(f"No source manifest: {manifest_path}")
    source = json.loads(manifest_path.read_text(encoding="utf-8"))
    if not source.get("files"):
        parser.error(f"No downloadable file list in {manifest_path}")
    directory = source_dir / "raw"
    directory.mkdir(parents=True, exist_ok=True)
    records = {}
    for filename, url in source["files"].items():
        destination = directory / filename
        if not destination.exists():
            destination.parent.mkdir(parents=True, exist_ok=True)
            request = urllib.request.Request(url, headers={"User-Agent": "Loki-dataset-research"})
            with urllib.request.urlopen(request, timeout=60) as response:
                destination.write_bytes(response.read())
        digest = hashlib.sha256()
        size = 0
        with destination.open("rb") as stream:
            for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(chunk)
                size += len(chunk)
        checksum = digest.hexdigest()
        expected = source.get("expected_sha256", {}).get(filename)
        if expected is not None and checksum != expected:
            raise ValueError(f"SHA-256 mismatch for {args.source}/{filename}")
        records[filename] = {"url": url, "bytes": size, "sha256": checksum}
        print(f"{args.source}/{filename}: {size} bytes")
    (source_dir / "download_manifest.json").write_text(
        json.dumps(records, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )


if __name__ == "__main__":
    main()
