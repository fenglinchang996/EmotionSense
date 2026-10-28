"""Annotate prepared short-text JSONL with Ollama into a source-named file."""

import argparse
import json
import re
import time
import urllib.error
import urllib.request
from pathlib import Path

from .merge import ANNOTATIONS_DIR, validate

OLLAMA_URL = "http://127.0.0.1:11434/api/chat"
DEFAULT_TAXONOMY = Path(__file__).resolve().parent.parent.parent / "taxonomy" / "taxonomy-fine.jsonl"
DEFAULT_PROMPT = """你是短文本情緒標註員。每筆輸入是獨立的一筆原文，整筆判斷，不自行拆句。
- 只標當前說話者或敘述者在文字中表達的情緒或輔助線索；不把被描述人物的感受、讀者的感受或事件本身的好壞算成說話者的情緒。
- 只選有原文線索支持的標籤；多個標籤各須有獨立線索，不因選了具體細類（如 amusement、excitement、romance）就自動補選同家族較寬的標籤（如 joy、love）。不要補造背景或動機。
- 無情緒線索的公文或客服套語（如「感謝您的來信」、「期待您的再次光臨」、「很遺憾通知您」）不自動選 gratitude、hope 或 regret；對他人的幫助、分享或善意道謝則可選 gratitude。
- 中文常見複合感受依原文線索拆解：「期待」視線索選 hope、desire 或 excitement（偏擔憂選 anxiety）；「無奈」選 helplessness，可並列 sadness、disappointment 或 annoyance；「委屈」選 sadness，可並列 anger、annoyance 或 helplessness；「心疼／不捨」選 compassion、caring 或 love，可並列 sadness；「心酸／鼻酸」選 sadness，可並列 gratitude 或 nostalgia。
- 資訊足夠而無明顯情緒或輔助線索時用 neutral；文字截斷或關鍵語境缺失（含缺乏前後文而無法判斷是字面情緒或反諷）時用 unknown，兩者均單獨使用。

逐筆輸出 record_id、labels、evidence；labels 是非空的標籤 Id 陣列。evidence 用繁體中文直接指出各個已選標籤對應的原文片段與原因（或判為 neutral／unknown 的原因），不寫未選標籤的排除過程或背景推測。只回傳一個含 items 陣列的 JSON 物件，不使用 Markdown。

可用標籤：
{taxonomy}"""


def read_prepared(path: Path) -> list[dict]:
    rows = []
    seen_text = set()
    seen_source = set()
    with path.open(encoding="utf-8") as stream:
        for line_number, line in enumerate(stream, 1):
            row = json.loads(line)
            location = f"{path}:{line_number}"
            if (
                not isinstance(row, dict)
                or not {"text", "source", "scope"} <= set(row)
                or set(row) - {"text", "source", "scope", "source_split"}
            ):
                raise ValueError(f"{location}: expected text, source, and scope, with optional source_split")
            if "source_split" in row and (
                not isinstance(row["source_split"], str)
                or row["source_split"] not in {"train", "dev", "test"}
            ):
                raise ValueError(f"{location}: source_split must be train, dev, or test")
            scope = row["scope"]
            if not isinstance(scope, dict) or set(scope) != {"formats", "genres", "topics", "classified_by"}:
                raise ValueError(f"{location}: invalid scope fields")
            for field in ("formats", "genres", "topics"):
                if not isinstance(scope[field], list):
                    raise ValueError(f"{location}: scope.{field} must be a list")
            if not isinstance(scope["classified_by"], dict) or set(scope["classified_by"]) != {"formats", "genres", "topics"}:
                raise ValueError(f"{location}: invalid scope.classified_by")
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
    if any("source_split" in row for row in rows) and any("source_split" not in row for row in rows):
        raise ValueError(f"{path}: source_split must be present for every record when used")
    return rows


def taxonomy_descriptions(path: Path) -> tuple[str, set[str], set[str]]:
    taxonomy = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
    if not taxonomy or len({item["id"] for item in taxonomy}) != len(taxonomy):
        raise ValueError(f"{path}: taxonomy is empty or Ids are duplicated")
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
                    raise ValueError(f"Model returned unexpected or repeated Id: {record_id}")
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
                raise ValueError("Model returned unexpected record Ids")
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
    parser.add_argument("input", type=Path, help="Prepared short-text JSONL")
    parser.add_argument("output", nargs="?", type=Path, help="Target JSONL; defaults to annotations/short-text.<dataset>.jsonl")
    parser.add_argument("--taxonomy", type=Path, default=DEFAULT_TAXONOMY)
    parser.add_argument("--taxonomy-version", default="fine")
    parser.add_argument("--model", required=True, help="Ollama model name for this annotation run")
    parser.add_argument("--think", action="store_true", help="Enable Ollama think mode; default off")
    parser.add_argument("--batch-size", type=int, default=20)
    parser.add_argument("--limit", type=int, help="Annotate at most this many remaining records")
    args = parser.parse_args()
    if args.batch_size < 1 or (args.limit is not None and args.limit < 1):
        parser.error("batch-size and limit must be positive")

    rows = read_prepared(args.input)
    dataset = rows[0]["source"]["dataset"]
    if not re.fullmatch(r"[A-Za-z0-9_-]+", dataset) or dataset in {"full", "train", "dev", "test"}:
        parser.error(f"Invalid dataset name for annotation filename: {dataset}")
    expected_name = f"short-text.{dataset}.jsonl"
    output = args.output or ANNOTATIONS_DIR / expected_name
    if output.parent.resolve() == ANNOTATIONS_DIR.resolve() and output.name != expected_name:
        parser.error(f"Annotations in {ANNOTATIONS_DIR} must be named {expected_name}")
    by_key = {(row["source"]["dataset"], row["source"]["record_id"]): row for row in rows}
    descriptions, allowed, exclusive = taxonomy_descriptions(args.taxonomy)
    prompt = DEFAULT_PROMPT.replace("{taxonomy}", descriptions)
    labeler = {
        "kind": "llm",
        "model": args.model,
        "reasoning": f"think={str(args.think).lower()}",
    }
    done = set()
    if output.exists():
        with output.open(encoding="utf-8") as stream:
            for line_number, line in enumerate(stream, 1):
                record = json.loads(line)
                location = f"{output}:{line_number}"
                key = (record["source"]["dataset"], record["source"]["record_id"])
                validate(record, key[0], location)
                if set(record["labels"]) - allowed or (len(record["labels"]) > 1 and set(record["labels"]) & exclusive):
                    raise ValueError(f"{location}: labels do not match the selected taxonomy")
                if (
                    key in done
                    or key not in by_key
                    or record["text"] != by_key[key]["text"]
                    or record.get("scope") != by_key[key].get("scope")
                    or record.get("source_split") != by_key[key].get("source_split")
                    or record.get("labeler") != labeler
                    or record.get("taxonomy_version") != args.taxonomy_version
                ):
                    raise ValueError(f"Existing candidate does not match source or run at {location}")
                done.add(key)
    pending = [row for row in rows if (row["source"]["dataset"], row["source"]["record_id"]) not in done]
    if args.limit is not None:
        pending = pending[:args.limit]
    if not pending:
        print(f"No pending records; {len(done)} already annotated")
        return
    output.parent.mkdir(parents=True, exist_ok=True)
    for start in range(0, len(pending), args.batch_size):
        batch = pending[start : start + args.batch_size]
        began = time.monotonic()
        annotations = annotate_batch(batch, prompt, allowed, exclusive, args.model, args.think, args.taxonomy_version, labeler)
        with output.open("a", encoding="utf-8") as stream:
            for record in annotations:
                stream.write(json.dumps(record, ensure_ascii=False, separators=(",", ":")) + "\n")
        print(f"Annotated {len(done) + start + len(batch)}/{len(done) + len(pending)} ({time.monotonic() - began:.1f}s)", flush=True)


if __name__ == "__main__":
    main()
