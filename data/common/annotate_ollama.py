"""Annotate prepared short-text JSONL with Ollama into an explicit candidate file."""

import argparse
import json
import re
import time
import urllib.error
import urllib.request
from pathlib import Path

from .merge_annotations import validate

OLLAMA_URL = "http://127.0.0.1:11434/api/chat"
DEFAULT_INSTRUCTIONS = Path(__file__).resolve().parent.parent / "annotation-instructions" / "short-text-ollama-v1.txt"


def read_prepared(path: Path) -> list[dict]:
    rows = []
    seen_text = set()
    seen_source = set()
    with path.open(encoding="utf-8") as stream:
        for line_number, line in enumerate(stream, 1):
            row = json.loads(line)
            location = f"{path}:{line_number}"
            if not isinstance(row, dict) or set(row) != {"text", "source"}:
                raise ValueError(f"{location}: expected text and source only")
            source = row["source"]
            if not isinstance(row["text"], str) or not row["text"].strip():
                raise ValueError(f"{location}: text must be nonempty")
            if not isinstance(source, dict) or set(source) != {"dataset", "record_id"} or any(
                not isinstance(value, str) or not value.strip() for value in source.values()
            ):
                raise ValueError(f"{location}: source must contain dataset and record_id")
            key = (source["dataset"], source["record_id"])
            if row["text"] in seen_text or key in seen_source:
                raise ValueError(f"{location}: duplicate text or source record")
            seen_text.add(row["text"])
            seen_source.add(key)
            rows.append(row)
    if not rows:
        raise ValueError(f"{path}: no prepared records")
    if len({row["source"]["dataset"] for row in rows}) != 1:
        raise ValueError(f"{path}: one prepared file must contain one dataset")
    return rows


def taxonomy_descriptions(path: Path) -> tuple[str, set[str], set[str]]:
    taxonomy = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
    if not taxonomy or len({item["id"] for item in taxonomy}) != len(taxonomy):
        raise ValueError(f"{path}: taxonomy is empty or IDs are duplicated")
    descriptions = []
    for label in taxonomy:
        description = f"{label['id']}：{label['zh']}；{label['definition_zh']}"
        if label.get("boundary_zh"):
            description += f"；界線：{label['boundary_zh']}"
        descriptions.append(description)
    return "\n".join(descriptions), {item["id"] for item in taxonomy}, {item["id"] for item in taxonomy if item.get("exclusive", False)}


def parse_response(content: str) -> object:
    content = content.strip()
    if content.startswith("```"):
        content = content.split("\n", 1)[1].rsplit("```", 1)[0].strip()
    return json.loads(content)


def annotate_batch(batch: list[dict], prompt: str, allowed: set[str], exclusive: set[str], model: str, think: bool, version: str, labeler: dict) -> list[dict]:
    request_items = [{"record_id": row["source"]["record_id"], "text": row["text"]} for row in batch]
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": prompt},
            {"role": "user", "content": json.dumps({"items": request_items}, ensure_ascii=False)},
        ],
        "format": "json",
        "stream": False,
        "think": think,
        "options": {"temperature": 0, "num_ctx": 16384, "num_predict": max(1200, len(batch) * 130)},
    }
    request = urllib.request.Request(
        OLLAMA_URL,
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    last_error = None
    for attempt in range(3):
        try:
            with urllib.request.urlopen(request, timeout=300) as response:
                result = json.load(response)
            candidates = parse_response(result["message"]["content"])["items"]
            if not isinstance(candidates, list) or len(candidates) != len(batch):
                raise ValueError("Model returned the wrong number of items")
            expected = {row["source"]["record_id"]: row["text"] for row in batch}
            by_id = {}
            for candidate in candidates:
                if not isinstance(candidate, dict) or not {"record_id", "labels", "evidence"} <= set(candidate):
                    raise ValueError("Model returned invalid item fields")
                record_id = candidate["record_id"]
                labels = candidate["labels"]
                evidence = candidate["evidence"]
                if not isinstance(record_id, str) or record_id not in expected or record_id in by_id:
                    raise ValueError(f"Model returned unexpected or repeated ID: {record_id}")
                if "text" in candidate and candidate["text"] != expected[record_id]:
                    raise ValueError(f"Model changed source text: {record_id}")
                if not isinstance(labels, list) or not labels or any(not isinstance(label, str) or label not in allowed for label in labels):
                    raise ValueError(f"Model returned invalid labels: {record_id}")
                if len(labels) != len(set(labels)) or (len(labels) > 1 and set(labels) & exclusive):
                    raise ValueError(f"Model combined incompatible labels: {record_id}")
                if not isinstance(evidence, str) or not evidence.strip():
                    raise ValueError(f"Model returned empty evidence: {record_id}")
                by_id[record_id] = (labels, evidence.strip())
            if set(by_id) != set(expected):
                raise ValueError("Model returned unexpected record IDs")
            return [
                {
                    **row,
                    "labels": by_id[row["source"]["record_id"]][0],
                    "taxonomy_version": version,
                    "verified": False,
                    "evidence": by_id[row["source"]["record_id"]][1],
                    "labeler": labeler,
                }
                for row in batch
            ]
        except (KeyError, TypeError, ValueError, json.JSONDecodeError, urllib.error.URLError) as error:
            last_error = error
            if attempt < 2:
                time.sleep(2 ** attempt)
    if len(batch) > 1:
        middle = len(batch) // 2
        return annotate_batch(batch[:middle], prompt, allowed, exclusive, model, think, version, labeler) + annotate_batch(batch[middle:], prompt, allowed, exclusive, model, think, version, labeler)
    raise RuntimeError(f"Could not annotate {batch[0]['source']['record_id']}: {last_error}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="Prepared source-only JSONL")
    parser.add_argument("output", type=Path, help="Separate candidate JSONL; never the canonical short-text.jsonl")
    parser.add_argument("--taxonomy", required=True, type=Path)
    parser.add_argument("--taxonomy-version", required=True)
    parser.add_argument("--prompt-file", type=Path, help="Versioned full prompt or template; defaults to short-text-ollama-v1")
    parser.add_argument("--model", required=True, help="Ollama model name for this annotation run")
    parser.add_argument("--think", action="store_true", help="Enable Ollama think mode; default off")
    parser.add_argument("--batch-size", type=int, default=20)
    parser.add_argument("--limit", type=int, help="Annotate at most this many remaining records")
    args = parser.parse_args()
    if args.batch_size < 1 or (args.limit is not None and args.limit < 1):
        parser.error("batch-size and limit must be positive")
    if args.output.name == "short-text.jsonl" or args.output.resolve() == args.input.resolve():
        parser.error("output must be a separate candidate file, not short-text.jsonl or the input")

    rows = read_prepared(args.input)
    by_key = {(row["source"]["dataset"], row["source"]["record_id"]): row for row in rows}
    descriptions, allowed, exclusive = taxonomy_descriptions(args.taxonomy)
    instruction_file = args.prompt_file or DEFAULT_INSTRUCTIONS
    instruction_version = instruction_file.stem
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*-v[1-9][0-9]*", instruction_version):
        parser.error("prompt file name must end in a readable version such as short-text-ollama-v1.txt")
    template = instruction_file.read_text(encoding="utf-8")
    if not template.strip() or template.count("{taxonomy}") > 1:
        parser.error("prompt file must be nonempty and contain at most one {taxonomy} placeholder")
    prompt = template.replace("{taxonomy}", descriptions)
    labeler = {
        "kind": "llm",
        "tool": "ollama",
        "model": args.model,
        "reasoning": f"think={str(args.think).lower()}",
        "instruction_version": instruction_version,
    }
    done = set()
    if args.output.exists():
        with args.output.open(encoding="utf-8") as stream:
            for line_number, line in enumerate(stream, 1):
                record = json.loads(line)
                location = f"{args.output}:{line_number}"
                key = (record["source"]["dataset"], record["source"]["record_id"])
                validate(record, key[0], location)
                if set(record["labels"]) - allowed or (len(record["labels"]) > 1 and set(record["labels"]) & exclusive):
                    raise ValueError(f"{location}: labels do not match the selected taxonomy")
                if key in done or key not in by_key or record["text"] != by_key[key]["text"] or record.get("labeler") != labeler or record.get("taxonomy_version") != args.taxonomy_version:
                    raise ValueError(f"Existing candidate does not match source or run at {location}")
                done.add(key)
    pending = [row for row in rows if (row["source"]["dataset"], row["source"]["record_id"]) not in done]
    if args.limit is not None:
        pending = pending[:args.limit]
    if not pending:
        print(f"No pending records; {len(done)} already annotated")
        return
    args.output.parent.mkdir(parents=True, exist_ok=True)
    for start in range(0, len(pending), args.batch_size):
        batch = pending[start : start + args.batch_size]
        began = time.monotonic()
        annotations = annotate_batch(batch, prompt, allowed, exclusive, args.model, args.think, args.taxonomy_version, labeler)
        with args.output.open("a", encoding="utf-8") as stream:
            for record in annotations:
                stream.write(json.dumps(record, ensure_ascii=False, separators=(",", ":")) + "\n")
        print(f"Annotated {len(done) + start + len(batch)}/{len(done) + len(pending)} ({time.monotonic() - began:.1f}s)", flush=True)


if __name__ == "__main__":
    main()
