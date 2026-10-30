"""Generate orthogonal synthesis blueprints for synthetic_short_text_zh.

Supports both the initial 15-batch baseline (1,200 records) and incremental
expansions that automatically inspect existing raw batches to avoid duplicate
IDs, over-represented topics/genres, and repeated scenarios.

Run from the project root:
    uv run python -m data.sources.synthetic_short_text_zh.short_text.blueprint
    uv run python -m data.sources.synthetic_short_text_zh.short_text.blueprint --add-per-label 5
"""

import argparse
from collections import Counter
import json
from pathlib import Path
import re

TASK_DIR = Path(__file__).resolve().parent
SOURCE_DIR = TASK_DIR.parent
ROOT = SOURCE_DIR.parent.parent.parent
TAXONOMY_PATH = ROOT / "taxonomy" / "taxonomy-fine.jsonl"
RAW_DIR = SOURCE_DIR / "raw"
BLUEPRINTS_DIR = RAW_DIR / "blueprints"
BATCHES_DIR = RAW_DIR / "batches"
DATASET_NAME = "synthetic_short_text_zh"

TOPICS = {
    "T01": "親密關係與友情（愛情、分手、伴侶互動、朋友聚散）",
    "T02": "家庭與照顧（親子、家人相處、家庭責任、長幼照護）",
    "T03": "工作與財務（職場專案、求職面試、上司同事、薪資投資）",
    "T04": "教育與成長（學校課業、考試升學、技能學習、自我突破）",
    "T05": "健康與身心（看診就醫、身體病痛、睡眠作息、心理狀態）",
    "T06": "日常生活與居住（租屋買房、家務整理、鄰里包裹、通勤交通）",
    "T07": "飲食與消費（餐廳外送、網購開箱、客服退換貨、日常採買）",
    "T08": "娛樂、文化與創作（影劇動漫、音樂演出、電玩遊戲、閱讀創作）",
    "T09": "旅行與觀光（國內外旅遊、訂房住宿、航班行程、景點體驗）",
    "T10": "科技與數位生活（手機電腦、軟體更新、網路社群、AI 與資訊安全）",
    "T11": "社會與政治（公共政策、民生議題、社會新聞、公民討論）",
    "T12": "科學與環境（天氣氣候、自然生態、環保防災、科普新知）",
    "T13": "宗教與信仰（廟宇參拜、祈福還願、信仰實踐、心靈寄託）",
    "T14": "運動與健身（球類賽事、重訓跑步、登山游泳、觀賽應援）",
}

GENRES = {
    "G01": "個人經驗（Threads/IG 日常動態、日記短句、個人抒發）",
    "G02": "評價與立場（Google 店家評論、網購評價、影劇遊戲短評、政策看法）",
    "G03": "虛構敘事與戲劇（小說情境句、具張力的角色台詞）",
    "G04": "訪談與自然交談（LINE 聊天訊息、朋友同事間的日常口語發話）",
    "G05": "討論與辯論（PTT 推噓文、Dcard/巴哈姆特留言回覆）",
    "G06": "報導與說明（新聞摘句、活動公告、科普或客觀事實陳述）",
    "G07": "抒情與韻文（現代詩短節、歌詞段落、富含意象的抒情句）",
}

LENGTH_TIERS = {
    "short": {
        "formats": ["F01"],
        "desc": "極短單句（1 句，6–20 字，如推文、短訊或直覺感嘆）",
    },
    "medium": {
        "formats": ["F01"],
        "desc": "標準完整單句（1 句，21–50 字，交代具體情境與感受）",
    },
    "multi": {
        "formats": ["F02"],
        "desc": "多句短評或短訊（2–4 句，51–160 字，含情境鋪陳或轉折）",
    },
    "fragment": {
        "formats": ["F09"],
        "desc": "語境截斷或殘片（1 句，4–25 字，省略關鍵主詞或前因後果）",
    },
}

STYLES = {
    "explicit": "直述型：自然使用情緒詞或感嘆詞直接抒發感受。",
    "implicit": "情境／行為描寫型：禁止直接出現該種子標籤的字面名稱，改以具體動作、生理反應或處境細節呈現。",
    "colloquial": "臺灣日常／社群口語型：自然融入臺灣日常對話、論壇推噓文或社群慣用語氣，避免書面翻譯腔。",
}

# 15 baseline groups of 80 records each (total 1,200 records)
BASELINE_BATCHES: list[tuple[str, list[tuple[str, int]]]] = [
    ("batch_01", [("joy", 20), ("amusement", 20), ("excitement", 20), ("contentment", 20)]),
    ("batch_02", [("satisfaction", 20), ("love", 20), ("adoration", 20), ("romance", 20)]),
    ("batch_03", [("caring", 20), ("compassion", 20), ("admiration", 20), ("pride", 20)]),
    ("batch_04", [("triumph", 20), ("gratitude", 20), ("desire", 20), ("optimism", 20)]),
    ("batch_05", [("hope", 20), ("relief", 20), ("sadness", 20), ("loneliness", 20)]),
    ("batch_06", [("grief", 20), ("disappointment", 20), ("boredom", 20), ("anger", 20)]),
    ("batch_07", [("annoyance", 20), ("fear", 20), ("horror", 20), ("nervousness", 20)]),
    ("batch_08", [("anxiety", 20), ("disgust", 20), ("contempt", 20), ("hate", 20)]),
    ("batch_09", [("jealousy", 20), ("envy", 20), ("remorse", 20), ("regret", 20)]),
    ("batch_10", [("guilt", 20), ("embarrassment", 20), ("awkwardness", 20), ("shame", 20)]),
    ("batch_11", [("pessimism", 20), ("hopelessness", 20), ("surprise", 20), ("awe", 20)]),
    ("batch_12", [("nostalgia", 20), ("approval", 20), ("disapproval", 20), ("helplessness", 20)]),
    ("batch_13", [("trust", 20), ("confidence", 20), ("curiosity", 20), ("confusion", 20)]),
    ("batch_14", [("doubt", 20), ("realization", 20), ("interest", 20), ("enthusiasm", 20)]),
    ("batch_15", [("neutral", 50), ("unknown", 30)]),
]

RECORD_ID_RE = re.compile(r"^syn-t\d{2}-g\d{2}-(\d{4,})$")


def load_taxonomy() -> dict[str, dict]:
    items = {}
    for line in TAXONOMY_PATH.read_text(encoding="utf-8").splitlines():
        if line.strip():
            item = json.loads(line)
            items[item["id"]] = item
    return items


def load_existing_batches() -> list[dict]:
    records = []
    if not BATCHES_DIR.exists():
        return records
    for path in sorted(BATCHES_DIR.glob("batch_*.jsonl")):
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                records.append(json.loads(line))
    return records


def allowed_genres_for_label(label_id: str) -> list[str]:
    if label_id == "neutral":
        return ["G06", "G06", "G01", "G02", "G03", "G04", "G05"]
    if label_id == "unknown":
        return ["G04", "G05", "G01", "G02", "G03"]
    if label_id in {"approval", "disapproval", "doubt", "curiosity", "confusion", "realization", "interest"}:
        return ["G02", "G05", "G01", "G04", "G03", "G06"]
    if label_id in {"nostalgia", "loneliness", "grief", "love", "romance", "adoration", "awe", "hope"}:
        return ["G01", "G03", "G04", "G05", "G02", "G07"]
    return ["G01", "G02", "G03", "G04", "G05"]


def style_schedule(label_id: str, count: int) -> list[str]:
    if label_id == "neutral":
        # Mix objective facts and "describing others' emotions objectively" hard negatives
        styles = []
        for i in range(count):
            if i % 2 == 0:
                styles.append("objective_fact（純客觀事實、行程、科普或新聞陳述，無說話者情緒）")
            else:
                styles.append(
                    "objective_third_party（困難負樣本：文字提及他人情緒或事件好壞，但當前說話者本身保持客觀中性，不帶自身情緒或評價）"
                )
        return styles
    if label_id == "unknown":
        styles = []
        for i in range(count):
            if i % 3 == 0:
                styles.append("truncated_fragment（文字截斷或缺少主詞／受詞，致無法判斷情緒歸屬）")
            elif i % 3 == 1:
                styles.append("ambiguous_sarcasm（缺乏前後文，無法判斷是真心正面還是反諷抱怨）")
            else:
                styles.append("missing_context（只有簡短反應或代名詞，關鍵語境缺失無法判讀具體情緒）")
        return styles

    # Standard 20-item cycle: 7 explicit (35%), 9 implicit (45%), 4 colloquial (20%)
    pattern = (
        ["implicit", "explicit", "implicit", "colloquial", "implicit"]
        + ["explicit", "implicit", "Explicit".lower(), "colloquial", "implicit"]
        + ["explicit", "implicit", "explicit", "colloquial", "implicit"]
        + ["explicit", "implicit", "implicit", "colloquial", "explicit"]
    )
    return [pattern[i % len(pattern)] for i in range(count)]


def length_schedule(label_id: str, count: int, styles: list[str]) -> list[str]:
    if label_id == "unknown":
        tiers = []
        for i, style in enumerate(styles):
            if style.startswith("truncated_fragment"):
                tiers.append("fragment")
            elif i % 2 == 0:
                tiers.append("short")
            else:
                tiers.append("medium")
        return tiers

    # 25% short (5/20), 35% medium (7/20), 40% multi (8/20)
    pattern = [
        "short", "medium", "multi", "medium", "multi",
        "short", "multi", "medium", "multi", "short",
        "medium", "multi", "short", "medium", "multi",
        "medium", "multi", "short", "medium", "multi",
    ]
    return [pattern[i % len(pattern)] for i in range(count)]


def build_label_specs(
    label_id: str,
    count: int,
    label_index: int,
    start_seq: int,
    batch_id: str,
    taxonomy: dict[str, dict],
    existing_records: list[dict],
) -> list[dict]:
    label_meta = taxonomy[label_id]
    existing_for_label = [r for r in existing_records if r.get("seed_label") == label_id]
    topic_counts = Counter()
    genre_counts = Counter()
    existing_texts = []

    for rec in existing_for_label:
        for t in rec.get("scope", {}).get("topics", []):
            topic_counts[t] += 1
        for g in rec.get("scope", {}).get("genres", []):
            genre_counts[g] += 1
        if rec.get("text"):
            existing_texts.append(rec["text"])

    topic_keys = sorted(TOPICS.keys())
    genre_pool = allowed_genres_for_label(label_id)
    styles = style_schedule(label_id, count)
    lengths = length_schedule(label_id, count, styles)

    specs = []
    for i in range(count):
        seq = start_seq + i
        # Pick least-used topic for this label, tie-breaking by rotated offset so labels don't align identically
        topic = min(
            topic_keys,
            key=lambda t: (topic_counts[t], (topic_keys.index(t) - label_index * 3 - i) % len(topic_keys)),
        )
        topic_counts[topic] += 1

        # Pick least-used allowed genre for this label
        genre = min(
            genre_pool,
            key=lambda g: (genre_counts[g], (genre_pool.index(g) - label_index - i) % len(genre_pool)),
        )
        genre_counts[genre] += 1

        record_id = f"syn-{topic.lower()}-{genre.lower()}-{seq:04d}"

        length_tier = lengths[i]
        style_key = styles[i]
        style_desc = STYLES.get(style_key, style_key)
        formats = LENGTH_TIERS[length_tier]["formats"]

        specs.append(
            {
                "record_id": record_id,
                "batch_id": batch_id,
                "seed_label": label_id,
                "seed_zh": label_meta["zh"],
                "definition_zh": label_meta["definition_zh"],
                "boundary_zh": label_meta.get("boundary_zh", ""),
                "length_tier": length_tier,
                "length_desc": LENGTH_TIERS[length_tier]["desc"],
                "style": style_key if style_key in STYLES else style_key.split("（", 1)[0],
                "style_desc": style_desc,
                "scope": {
                    "formats": formats,
                    "genres": [genre],
                    "topics": [topic],
                    "classified_by": {
                        "formats": "rule",
                        "genres": "rule",
                        "topics": "rule",
                    },
                },
                "genre_desc": f"{genre}：{GENRES[genre]}",
                "topic_desc": f"{topic}：{TOPICS[topic]}",
                "existing_texts_for_label": existing_texts[-15:] if existing_texts else [],
            }
        )
    return specs


def max_existing_seq(records: list[dict]) -> int:
    max_seq = 0
    for rec in records:
        m = RECORD_ID_RE.match(rec.get("record_id", ""))
        if m:
            max_seq = max(max_seq, int(m.group(1)))
    return max_seq


def generate_baseline_blueprints(taxonomy: dict[str, dict], existing: list[dict]) -> list[Path]:
    BLUEPRINTS_DIR.mkdir(parents=True, exist_ok=True)
    written = []
    existing_ids = {r["record_id"] for r in existing}
    label_counter = 0
    next_seq = 1

    for batch_id, label_plan in BASELINE_BATCHES:
        out_path = BLUEPRINTS_DIR / f"{batch_id}.jsonl"
        batch_specs = []
        for label_id, count in label_plan:
            specs = build_label_specs(
                label_id=label_id,
                count=count,
                label_index=label_counter,
                start_seq=next_seq,
                batch_id=batch_id,
                taxonomy=taxonomy,
                existing_records=[],
            )
            next_seq += count
            # Filter out any record_id already generated if re-running partially
            specs = [s for s in specs if s["record_id"] not in existing_ids]
            batch_specs.extend(specs)
            label_counter += 1

        if batch_specs:
            content = "".join(
                json.dumps(spec, ensure_ascii=False, separators=(",", ":")) + "\n"
                for spec in batch_specs
            )
            out_path.write_text(content, encoding="utf-8")
            written.append(out_path)
    return written


def generate_expansion_blueprint(
    taxonomy: dict[str, dict],
    existing: list[dict],
    target_labels: list[str],
    add_per_label: int,
) -> Path:
    BLUEPRINTS_DIR.mkdir(parents=True, exist_ok=True)
    blueprint_paths = sorted(BLUEPRINTS_DIR.glob("batch_*.jsonl"))
    existing_batch_nums = []
    for p in blueprint_paths + list(BATCHES_DIR.glob("batch_*.jsonl")):
        m = re.match(r"batch_(\d+)\.jsonl$", p.name)
        if m:
            existing_batch_nums.append(int(m.group(1)))
    next_batch_num = max(existing_batch_nums, default=15) + 1
    batch_id = f"batch_{next_batch_num:02d}"
    out_path = BLUEPRINTS_DIR / f"{batch_id}.jsonl"

    # Unfinished blueprints already reserve IDs, even before raw text is written.
    reserved = [json.loads(line) for path in blueprint_paths
                for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    next_seq = max(1200, max_existing_seq(existing), max_existing_seq(reserved)) + 1
    batch_specs = []
    for idx, label_id in enumerate(target_labels):
        if label_id not in taxonomy:
            raise ValueError(f"Unknown taxonomy label: {label_id}")
        specs = build_label_specs(
            label_id=label_id,
            count=add_per_label,
            label_index=idx,
            start_seq=next_seq,
            batch_id=batch_id,
            taxonomy=taxonomy,
            existing_records=existing,
        )
        next_seq += add_per_label
        batch_specs.extend(specs)

    content = "".join(
        json.dumps(spec, ensure_ascii=False, separators=(",", ":")) + "\n"
        for spec in batch_specs
    )
    out_path.write_text(content, encoding="utf-8")
    return out_path


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--add-per-label",
        type=int,
        default=0,
        help="Generate an expansion batch adding N new records per selected label",
    )
    parser.add_argument(
        "--labels",
        type=str,
        default="",
        help="Comma-separated label IDs for expansion (default: all 58 labels)",
    )
    args = parser.parse_args()

    taxonomy = load_taxonomy()
    existing = load_existing_batches()

    if args.add_per_label > 0:
        target_labels = (
            [item.strip() for item in args.labels.split(",") if item.strip()]
            if args.labels
            else list(taxonomy.keys())
        )
        path = generate_expansion_blueprint(
            taxonomy, existing, target_labels, args.add_per_label
        )
        print(f"Wrote expansion blueprint: {path} ({len(target_labels) * args.add_per_label} specs)")
    else:
        paths = generate_baseline_blueprints(taxonomy, existing)
        print(f"Wrote {len(paths)} baseline blueprint files under {BLUEPRINTS_DIR}")


if __name__ == "__main__":
    main()
