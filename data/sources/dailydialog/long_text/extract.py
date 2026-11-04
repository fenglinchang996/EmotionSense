from .common import EXTRACTED, TASK_DIR, read_records, write_records

STRUCTURED = TASK_DIR.parent / "structured"
SPLITS = ("test", "validation", "train")


def extract_records():
    seen = set()
    records = []

    for split in SPLITS:
        path = STRUCTURED / f"{split}.jsonl"

        for record in read_records(path):
            key = tuple(unit["text"] for unit in record["units"])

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
                    "units": [{**unit, "speaker_id": None} for unit in record["units"]],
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
