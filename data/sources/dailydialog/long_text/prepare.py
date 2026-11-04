from .common import CANDIDATES, PREPARED, read_records, write_records


def prepare_records():
    records = []

    for record in read_records(CANDIDATES):
        records.append(
            {
                **record,
                "units": [
                    {
                        "text": unit["text"],
                        "speaker_id": unit["speaker_id"],
                        "original_labels": [unit["emotion"]],
                    }
                    for unit in record["units"]
                ],
            }
        )

    return records


def main():
    records = prepare_records()
    write_records(PREPARED, records)

    print(f"Dialogue count: {len(records)}")
    print(f"Unit count: {sum(len(record['units']) for record in records)}")
    print(f"Output: {PREPARED}")

    output_records = read_records(PREPARED)
    first = next(output_records)
    print(f"first record:\n{first}")


if __name__ == "__main__":
    main()
