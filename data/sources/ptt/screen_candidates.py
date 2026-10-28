"""Screen PTT short-text candidates with a local Ollama model.

Run from the project root:
uv run python -m data.sources.ptt.screen_candidates --status
uv run python -m data.sources.ptt.screen_candidates --limit 20
"""

from __future__ import annotations

import argparse
from collections import Counter
import json
import os
from pathlib import Path
import re
import time
import urllib.error
import urllib.request


SOURCE = Path(__file__).resolve().parent
INPUT = SOURCE / "candidates" / "short-text.jsonl"
OUTPUT = SOURCE / "candidates" / "screening-decisions.jsonl"
OLLAMA_URL = "http://127.0.0.1:11434/api/chat"
MODEL = "muse-glimmer:30b-mlx"
PROMPT_VERSION = "ptt-push-screen-v5"
RECORD_ID = re.compile(r"([^:]+):(M\.[^:]+):push-(\d{5,})(?:-(\d{5,}))?")
DECISIONS = {"keep", "drop", "uncertain"}
MAX_BATCH_CHARS = 2000

PROMPT = """你是 PTT 短文本候選篩選員。每個 target 是一筆推文候選，可能由相鄰同帳號的數行推文合併；換行表示原始推文交界。請只根據 target 整體判斷它能否作為一筆可閱讀的短文本；不要推測看不到的前後文，也不要改寫原文。

請逐筆選一個 decision：
- keep：target 本身可讀成一句或多句完整表達。短句如「太棒了！」可保留；沒有標點、回應上文或沒有明顯情緒也不妨礙保留。
- drop：target 明顯在詞語或句子中途斷掉，單獨無法閱讀，例如「你說什」。單字、短語、制式附和或致謝，例如「推」「+1」「謝謝大大」「感恩」，不作為單筆短文本，也選 drop。明顯只有符號或雜訊、沒有可讀文字也選 drop。
- uncertain：target 可能是前後文的一部分，但單看這則推文無法確認。不要只因長度、沒有句號或需要上文，就判 drop。

只輸出符合指定 JSON 結構的 items。每筆保留原 record_id，附上 decision 和一句繁體中文簡短 reason。"""

RESPONSE_SCHEMA = {
    "type": "object",
    "properties": {
        "items": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "record_id": {"type": "string"},
                    "decision": {"type": "string", "enum": sorted(DECISIONS)},
                    "reason": {"type": "string"},
                },
                "required": ["record_id", "decision", "reason"],
                "additionalProperties": False,
            },
        }
    },
    "required": ["items"],
    "additionalProperties": False,
}


def read_candidates(path: Path) -> list[dict]:
    rows = []
    seen = set()
    with path.open(encoding="utf-8") as stream:
        for number, line in enumerate(stream, 1):
            row = json.loads(line)
            location = f"{path}:{number}"
            if not isinstance(row, dict) or set(row) != {"text", "source"}:
                raise ValueError(f"{location}: expected text and source")
            source = row["source"]
            if (
                not isinstance(row["text"], str)
                or not row["text"].strip()
                or not isinstance(source, dict)
                or set(source) != {"dataset", "record_id"}
                or source["dataset"] != "ptt"
                or not isinstance(source["record_id"], str)
                or not RECORD_ID.fullmatch(source["record_id"])
            ):
                raise ValueError(f"{location}: invalid PTT candidate")
            record_id = source["record_id"]
            match = RECORD_ID.fullmatch(record_id)
            if match.group(4) is not None and int(match.group(4)) <= int(match.group(3)):
                raise ValueError(f"{location}: invalid push index range")
            if record_id in seen:
                raise ValueError(f"{location}: duplicate record_id {record_id}")
            seen.add(record_id)
            rows.append(row)
    if not rows:
        raise ValueError(f"{path}: no candidates")
    return rows


def read_decisions(path: Path) -> tuple[dict[str, dict], dict[str, dict]]:
    decisions = {}
    by_text = {}
    if not path.exists():
        return decisions, by_text
    with path.open(encoding="utf-8") as stream:
        for number, line in enumerate(stream, 1):
            row = json.loads(line)
            location = f"{path}:{number}"
            if (
                not isinstance(row, dict)
                or set(row) != {"record_id", "text", "decision", "reason", "model", "thinking", "prompt_version"}
                or not isinstance(row["record_id"], str)
                or not RECORD_ID.fullmatch(row["record_id"])
                or not isinstance(row["text"], str)
                or not isinstance(row["decision"], str)
                or row["decision"] not in DECISIONS
                or not isinstance(row["reason"], str)
                or not row["reason"].strip()
                or not isinstance(row["model"], str)
                or not row["model"].strip()
                or not isinstance(row["thinking"], str)
                or row["thinking"] not in {"false", "low", "high"}
                or not isinstance(row["prompt_version"], str)
                or not row["prompt_version"].strip()
            ):
                raise ValueError(f"{location}: invalid screening decision")
            record_id = row["record_id"]
            if record_id in decisions and decisions[record_id]["text"] == row["text"]:
                raise ValueError(f"{location}: repeated decision for unchanged Id {record_id}")
            decisions[record_id] = row
            by_text[row["text"]] = row
    return decisions, by_text


def request_item(row: dict, index: int) -> dict:
    return {
        "record_id": f"item-{index:02d}",
        "target": row["text"],
    }


def make_batches(rows: list[dict], batch_size: int):
    batch = []
    size = len(PROMPT)
    for row in rows:
        item = request_item(row, len(batch))
        item_size = len(json.dumps(item, ensure_ascii=False))
        if len(PROMPT) + item_size > MAX_BATCH_CHARS:
            raise ValueError(f"Candidate exceeds request size limit: {row['source']['record_id']}")
        if batch and (len(batch) >= batch_size or size + item_size > MAX_BATCH_CHARS):
            yield batch
            batch = []
            size = len(PROMPT)
            item = request_item(row, 0)
            item_size = len(json.dumps(item, ensure_ascii=False))
        batch.append(item)
        size += item_size
    if batch:
        yield batch


def screen_batch(items: list[dict], model: str, thinking: str, num_ctx: int, timeout: int) -> list[dict]:
    expected = {item["record_id"] for item in items}
    output_tokens = {
        "false": max(180, 100 * len(items)),
        "low": max(600, 400 * len(items)),
        "high": max(900, 750 * len(items)),
    }[thinking]
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": PROMPT},
            {"role": "user", "content": json.dumps({"items": items}, ensure_ascii=False)},
        ],
        "format": RESPONSE_SCHEMA,
        "stream": False,
        "think": False if thinking == "false" else thinking,
        "keep_alive": "1m",
        "options": {
            "temperature": 0,
            "num_ctx": num_ctx,
            "num_predict": output_tokens,
        },
    }
    request = urllib.request.Request(
        OLLAMA_URL,
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    last_error = None
    for attempt in range(2):
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                result = json.load(response)
            if result.get("done_reason") != "stop":
                raise ValueError(f"Ollama stopped with {result.get('done_reason')}")
            candidates = json.loads(result["message"]["content"])["items"]
            if not isinstance(candidates, list) or len(candidates) != len(items):
                raise ValueError("Wrong number of screening decisions")
            by_id = {}
            for candidate in candidates:
                if not isinstance(candidate, dict) or set(candidate) != {"record_id", "decision", "reason"}:
                    raise ValueError("Invalid decision fields")
                record_id = candidate["record_id"]
                if record_id not in expected or record_id in by_id:
                    raise ValueError(f"Unexpected or repeated record_id: {record_id}")
                if not isinstance(candidate["decision"], str) or candidate["decision"] not in DECISIONS:
                    raise ValueError(f"Invalid decision for {record_id}")
                if not isinstance(candidate["reason"], str) or not candidate["reason"].strip():
                    raise ValueError(f"Missing reason for {record_id}")
                by_id[record_id] = candidate
            if set(by_id) != expected:
                raise ValueError("Missing record_id in Ollama response")
            return [by_id[item["record_id"]] for item in items]
        except (KeyError, TypeError, ValueError, json.JSONDecodeError, urllib.error.URLError, TimeoutError) as error:
            last_error = error
            if attempt == 0:
                time.sleep(2)
    if len(items) > 1:
        middle = len(items) // 2
        return screen_batch(items[:middle], model, thinking, num_ctx, timeout) + screen_batch(items[middle:], model, thinking, num_ctx, timeout)
    raise RuntimeError(f"Could not screen {items[0]['record_id']}: {last_error}")


def append_decisions(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as stream:
        for row in rows:
            stream.write(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n")
        stream.flush()
        os.fsync(stream.fileno())


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=INPUT)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    parser.add_argument("--model", default=MODEL)
    parser.add_argument("--batch-size", type=int, default=8)
    parser.add_argument("--limit", type=int, help="Ask Ollama about at most this many pending unique texts")
    parser.add_argument("--all", action="store_true", help="Screen all pending candidates")
    parser.add_argument("--num-ctx", type=int, default=8192)
    parser.add_argument("--thinking", choices=("false", "low", "high"), default="high", help="Ollama reasoning level")
    parser.add_argument("--timeout", type=int, default=300)
    parser.add_argument("--pause", type=float, default=0, help="Seconds to pause between batches")
    parser.add_argument("--status", action="store_true", help="Compare candidates and decisions without writing or calling Ollama")
    parser.add_argument("--show-prompt", action="store_true", help="Print the fixed screening prompt and exit")
    args = parser.parse_args()
    if args.show_prompt:
        print(f"{PROMPT_VERSION}\n\n{PROMPT}")
        return
    if args.batch_size < 1 or args.num_ctx < 1024 or args.timeout < 1 or args.pause < 0 or (args.limit is not None and args.limit < 1):
        parser.error("batch-size, limit, num-ctx, and timeout must be positive; pause must be nonnegative")
    if args.all and args.limit is not None:
        parser.error("Choose either --limit or --all")
    if not args.status and not args.all and args.limit is None:
        parser.error("Choose --limit N for a bounded run or --all for all pending candidates")
    try:
        rows = read_candidates(args.input)
        decisions, by_text = read_decisions(args.output)
        by_id = {row["source"]["record_id"]: row for row in rows}
        changed = [record_id for record_id, row in by_id.items() if record_id in decisions and decisions[record_id]["text"] != row["text"]]
        stale = [record_id for record_id in decisions if record_id not in by_id]
        active = {record_id: decision for record_id, decision in decisions.items() if record_id in by_id and by_id[record_id]["text"] == decision["text"]}
        counts = Counter(decision["decision"] for decision in active.values())
        pending = [row for record_id, row in by_id.items() if record_id not in active]
        reusable = [row for row in pending if row["text"] in by_text]
        new_by_text = {}
        for row in pending:
            if row["text"] not in by_text:
                new_by_text.setdefault(row["text"], []).append(row)
        print(f"Candidates: {len(rows)}; unique texts: {len({row['text'] for row in rows})}; "
              f"active decisions: {len(active)} (keep: {counts['keep']}, drop: {counts['drop']}, uncertain: {counts['uncertain']}); "
              f"reusable by text: {len(reusable)}; pending unique Ollama texts: {len(new_by_text)}; "
              f"changed IDs: {len(changed)}; removed IDs: {len(stale)}", flush=True)
        for label, record_ids in (("changed", changed), ("removed", stale)):
            if record_ids:
                print(f"{label} examples: {', '.join(record_ids[:5])}", flush=True)
        if args.status:
            return
        if reusable:
            append_decisions(args.output, [
                {**by_text[row["text"]], "record_id": row["source"]["record_id"]}
                for row in reusable
            ])
            print(f"Reused {len(reusable)} decisions with identical text", flush=True)
        if not new_by_text:
            return
        new_texts = list(new_by_text)
        if args.limit is not None:
            new_texts = new_texts[: args.limit]
        completed = 0
        for batch in make_batches([new_by_text[text][0] for text in new_texts], args.batch_size):
            results = screen_batch(batch, args.model, args.thinking, args.num_ctx, args.timeout)
            saved = []
            for item, result in zip(batch, results):
                for row in new_by_text[item["target"]]:
                    saved.append({
                        "record_id": row["source"]["record_id"],
                        "text": item["target"],
                        "decision": result["decision"],
                        "reason": result["reason"].strip(),
                        "model": args.model,
                        "thinking": args.thinking,
                        "prompt_version": PROMPT_VERSION,
                    })
            append_decisions(args.output, saved)
            completed += len(batch)
            print(f"Screened {completed}/{len(new_texts)} new unique texts; saved {len(saved)} ID decisions", flush=True)
            if args.pause and completed < len(new_texts):
                time.sleep(args.pause)
    except (OSError, ValueError, RuntimeError, urllib.error.URLError) as error:
        parser.exit(1, f"Error: {error}\n")
    except KeyboardInterrupt:
        parser.exit(130, "Stopped; completed batches are saved.\n")


if __name__ == "__main__":
    main()
