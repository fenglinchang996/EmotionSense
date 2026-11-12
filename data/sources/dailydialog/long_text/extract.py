from .common import EXTRACTED, TASK_DIR, read_records, write_records

STRUCTURED = TASK_DIR.parent / "structured"
SPLITS = ("test", "validation", "train")


def collapse_repeated_dialogue(units):
    texts = tuple(unit["text"] for unit in units)
    count = len(texts)

    for block_size in range(2, count // 2 + 1):
        if count % block_size != 0:
            continue

        block = texts[:block_size]
        repeats = count // block_size

        if block * repeats == texts:
            return units[:block_size]

    return units


def extract_records():
    seen = set()
    records = []

    for split in SPLITS:
        path = STRUCTURED / f"{split}.jsonl"

        for record in read_records(path):
            units = collapse_repeated_dialogue(record["units"])
            key = tuple(unit["text"] for unit in units)

            if key in seen:
                continue

            seen.add(key)
            records.append(
                {
                    "source": {
                        "dataset": "dailydialog",
                        "record_id": record["record_id"],
                    },
                    "kind": "dialogue",
                    "source_split": "dev" if split == "validation" else split,
                    "units": [
                        {**unit, "speaker_id": "A" if index % 2 == 0 else "B"}
                        for index, unit in enumerate(units)
                    ],
                }
            )

    return records


def main():
    records = extract_records()
    write_records(EXTRACTED, records)

    print(f"Dialogus count: {len(records)}")
    print(f"Line count: { sum(len(record["units"]) for record in records) }")
    print(f"Output: {EXTRACTED}")

    output_records = read_records(EXTRACTED)
    first = next(output_records)
    print(f"first record:\n{first}")


if __name__ == "__main__":
    main()
