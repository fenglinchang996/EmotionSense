"""Classify Chinese EmoBank F/G/T with Ollama; save decisions by record Id."""

import argparse
import json
from collections import Counter

from data.common.scope_decisions import append_decisions, read_decisions
from data.common.scope_ollama import batches, classify_batch

from .extract import SOURCE, load_candidates

DECISIONS = SOURCE / "scope-decisions" / "short-text.jsonl"

PROMPT_VERSION = "v2"
PROMPT = """依每筆保留的原文與可信的來源資訊判斷收集範圍。

F 文本格式，可複選：F01 完整句；F02 完整短評或短訊；F03 獨白、散文或完整文章；F04 線性對話；F05 主文與回覆串；F06 敘述與對白交錯；F07 分支敘事；F08 詩詞或歌詞；F09 片段或摘錄。F01 的「完整」不表示不需要上下文。已知從較長原文摘出的完整句同時用 F01、F09；未完片段只用 F09。不能僅憑句子內容猜測是否摘錄，也不要因為缺標點就判 F09。CVAS 來源稱為句子，但有未完片段；CVAT 的 category 不能證明每筆都是摘錄。
G 文類，可複選：G01 個人經驗；G02 評價與立場；G03 虛構敘事與戲劇；G04 訪談與自然交談；G05 討論與辯論；G06 報導與說明；G07 抒情與韻文。有可信原篇文類時優先採用；沒有時，只在這筆文字本身能辨識文類時標註，不要把情緒語句一律當成 G02。
T 主題，第一個是主要主題，可加次要主題：T01 親密關係與友情；T02 家庭與照顧；T03 工作與財務；T04 教育與成長；T05 健康與身心；T06 日常生活與居住；T07 飲食與消費；T08 娛樂、文化與創作；T09 旅行與觀光；T10 科技與數位生活；T11 社會與政治；T12 科學與環境；T13 宗教與信仰；T14 運動與健身。休閒依實際活動歸類，普通的「相信自己」不是 T13。T 以這筆文字實際談到的主題為準；來源資訊只用來釐清語境，不直接套用原篇主題。只有文字確實談到其他主題時才加次要代碼。
category 是來源線索，不直接決定 F、G、T。沒有足夠依據的軸用空陣列。"""


def source_item(row: dict) -> dict:
    record_id = row["source"]["record_id"]
    return {
        "record_id": record_id,
        **row["scope_input"],
        "text": row["text"],
    }


def remove_unverified_excerpt(scope: dict) -> bool:
    """Remove F09 beside F01 when this source has no excerpt provenance."""
    formats = scope["formats"]
    if "F01" not in formats or "F09" not in formats:
        return False
    scope["formats"] = [code for code in formats if code != "F09"]
    return True


def save_decision(candidate: dict, input_row: dict, model: str) -> dict:
    record_id = candidate["record_id"]
    scope = {field: candidate[field] for field in ("formats", "genres", "topics")}
    if remove_unverified_excerpt(scope):
        format_method = "rule"
    elif record_id.startswith("CVAS-") and scope["formats"] == ["F02"]:
        scope["formats"] = ["F01"]
        format_method = "rule"
    else:
        format_method = f"ollama:{model}"
    scope["classified_by"] = {
        field: None if not scope[field] else format_method if field == "formats" else f"ollama:{model}"
        for field in ("formats", "genres", "topics")
    }
    return {
        "record_id": record_id,
        "input": input_row,
        "scope": scope,
        "prompt_version": PROMPT_VERSION,
        "model": model,
    }


def print_summary() -> None:
    decisions = [json.loads(line) for line in DECISIONS.read_text(encoding="utf-8").splitlines()]
    print(f"Saved {len(decisions)} classifications in {DECISIONS}")
    for field in ("formats", "genres", "topics"):
        codes = Counter(code for entry in decisions for code in entry["scope"][field])
        classifiers = [entry["scope"]["classified_by"][field] for entry in decisions]
        methods = Counter(value.split(":", 1)[0] if value else "unclassified" for value in classifiers)
        models = Counter(value for value in classifiers if value and value != "rule")
        print(f"{field}: codes={dict(sorted(codes.items()))}; methods={dict(methods)}; models={dict(models)}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", required=True)
    parser.add_argument("--batch-size", type=int, default=8, help="Maximum records per Ollama request")
    parser.add_argument(
        "--max-batch-chars", type=int, default=4000, help="Maximum approximate input characters per request"
    )
    parser.add_argument("--limit", type=int, help="Classify at most this many pending records")
    args = parser.parse_args()
    if (
        not args.model.strip()
        or args.batch_size < 1
        or args.max_batch_chars < 1
        or (args.limit is not None and args.limit < 1)
    ):
        parser.error("model must be nonempty; batch limits and limit must be positive")
    rows = load_candidates()
    by_id = {row["source"]["record_id"]: row for row in rows}
    done = set(read_decisions(DECISIONS, rows))
    print(f"Scope prompt {PROMPT_VERSION}; {len(done)} saved decisions", flush=True)
    pending = [source_item(row) for row in rows if row["source"]["record_id"] not in done]
    if args.limit is not None:
        pending = pending[:args.limit]
    processed = len(done)
    for batch in batches(pending, PROMPT, args.batch_size, args.max_batch_chars):
        candidates = classify_batch(batch, PROMPT, args.model)
        entries = [save_decision(candidate, by_id[candidate["record_id"]], args.model) for candidate in candidates]
        append_decisions(DECISIONS, entries)
        processed += len(batch)
        print(f"Classified {processed}/{len(rows)}", flush=True)
    if DECISIONS.exists():
        print_summary()
    else:
        print("No classifications saved")


if __name__ == "__main__":
    main()
