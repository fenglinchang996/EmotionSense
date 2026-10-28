"""Shared Ollama request, batching, and output validation for F/G/T classification."""

import json
import re
import time
import urllib.error
import urllib.request

OLLAMA_URL = "http://127.0.0.1:11434/api/chat"
OUTPUT_FORMAT = (
    '只回傳 JSON 物件：{"items":[["record_id",["F01"],["G02"],["T08"]]]}。'
    "每筆依序為 record_id、formats、genres、topics；無法判定的軸用空陣列。"
)
FIELDS = ("formats", "genres", "topics")
VALID = {
    "formats": {f"F{i:02d}" for i in range(1, 10)},
    "genres": {f"G{i:02d}" for i in range(1, 8)},
    "topics": {f"T{i:02d}" for i in range(1, 15)},
}


def response_items(content: str) -> list:
    """Read a JSON response, optionally enclosed by one Markdown code fence."""
    content = content.strip()
    if content.startswith("```"):
        match = re.fullmatch(
            r"```(?:json)?[ \t]*\r?\n(.*?)\r?\n```",
            content,
            flags=re.DOTALL | re.IGNORECASE,
        )
        if not match:
            raise ValueError("Invalid JSON code fence")
        content = match.group(1)
    return json.loads(content)["items"]


def batches(items: list[dict], prompt: str, max_records: int, max_chars: int):
    """Bound both record count and approximate input size before each request."""
    if max_records < 1 or max_chars < 1:
        raise ValueError("Batch limits must be positive")
    base_size = len(prompt) + len(OUTPUT_FORMAT)
    batch = []
    size = base_size
    for item in items:
        item_size = len(json.dumps(item, ensure_ascii=False))
        if base_size + item_size > max_chars:
            raise ValueError(f"Record exceeds Ollama input budget: {item['record_id']}")
        if batch and (len(batch) >= max_records or size + item_size > max_chars):
            yield batch
            batch = []
            size = base_size
        batch.append(item)
        size += item_size
    if batch:
        yield batch


def classify_batch(items: list[dict], prompt: str, model: str) -> list[dict]:
    """Return validated classifications in the same order as the input items."""
    if not items:
        return []
    expected = {item["record_id"] for item in items}
    if len(expected) != len(items):
        raise ValueError("Repeated record Id in Ollama input")
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": f"{prompt}\n\n{OUTPUT_FORMAT}"},
            {"role": "user", "content": json.dumps({"items": items}, ensure_ascii=False)},
        ],
        "format": "json",
        "stream": False,
        "think": False,
        "options": {"temperature": 0, "num_ctx": 16384, "num_predict": max(600, 100 * len(items))},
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
                content = json.load(response)["message"]["content"]
            candidates = response_items(content)
            if not isinstance(candidates, list) or len(candidates) != len(items):
                raise ValueError("Wrong number of classifications")
            by_id = {}
            for candidate in candidates:
                if not isinstance(candidate, list) or len(candidate) != 4:
                    raise ValueError("Invalid classification fields")
                record_id = candidate[0]
                if not isinstance(record_id, str) or record_id not in expected or record_id in by_id:
                    raise ValueError(f"Unexpected or repeated record Id: {record_id}")
                axes = dict(zip(FIELDS, candidate[1:]))
                for field, values in axes.items():
                    if (
                        not isinstance(values, list)
                        or any(not isinstance(value, str) or value not in VALID[field] for value in values)
                        or len(values) != len(set(values))
                    ):
                        raise ValueError(f"Invalid {field} for {record_id}")
                by_id[record_id] = {"record_id": record_id, **axes}
            if set(by_id) != expected:
                raise ValueError("Missing record Id")
            return [by_id[item["record_id"]] for item in items]
        except (KeyError, TypeError, ValueError, json.JSONDecodeError, urllib.error.URLError) as error:
            last_error = error
            if attempt < 2:
                time.sleep(2 ** attempt)
    if len(items) > 1:
        middle = len(items) // 2
        return classify_batch(items[:middle], prompt, model) + classify_batch(items[middle:], prompt, model)
    raise RuntimeError(f"Could not classify {items[0]['record_id']}: {last_error}")
