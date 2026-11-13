from .common import EXTRACTED, SPLITS, STRUCTURED, read_records, write_records


def extract_records():
    seen = set()
    records = []

    for split in SPLITS:
        path = STRUCTURED / f"{split}.jsonl"

        for record in read_records(path):
            units = [
                {**unit, "text": unit["text"].strip(), "speaker_id": None}
                for unit in record["units"]
                if unit["text"].strip()
            ]
            if not units:
                continue

            key = tuple(unit["text"] for unit in units)
            if key in seen:
                continue

            seen.add(key)

            records.append(
                {
                    "source": {
                        "dataset": "goemotions",
                        "record_id": record["record_id"],
                    },
                    "kind": "short_text",
                    "source_split": split,
                    "units": units,
                }
            )

    return records


def main():
    records = extract_records()
    write_records(EXTRACTED, records)

    print(f"Record count: {len(records)}")
    print(f"Output: {EXTRACTED}")
    print(f"first record:\n{records[0]}")


if __name__ == "__main__":
    main()
