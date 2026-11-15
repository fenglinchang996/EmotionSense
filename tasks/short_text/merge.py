from .common import FULL_PATH, SOURCES_DIR, load_config, read_jsonl, write_jsonl


def merge_annotations() -> int:
    config = load_config()
    datasets = config["data"]["datasets"]

    seen = set()
    records = []

    for dataset in datasets:
        path = SOURCES_DIR / dataset / "annotations.jsonl"
        for record in read_jsonl(path):
            key = tuple(unit["text"] for unit in record["units"])
            if key in seen:
                continue
            seen.add(key)
            records.append(record)

    write_jsonl(FULL_PATH, records)
    return len(records)


def main() -> None:
    count = merge_annotations()
    print(f"Merged {count} records into {FULL_PATH}")


if __name__ == "__main__":
    main()
