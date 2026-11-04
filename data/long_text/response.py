def object_schema(properties: dict) -> dict:
    return {
        "type": "object",
        "properties": properties,
        "required": list(properties),
        "additionalProperties": False,
    }


def build_response_schema(taxonomy: list[dict]) -> dict:
    source = object_schema(
        {"dataset": {"type": "string"}, "record_id": {"type": "string"}}
    )

    decision = object_schema(
        {
            "unit_index": {"type": "integer"},
            "labels": {
                "type": "array",
                "items": {
                    "type": "string",
                    "enum": [label["id"] for label in taxonomy],
                },
            },
            "evidence": {"type": "string"},
        }
    )

    record = object_schema(
        {
            "source": source,
            "decisions": {
                "type": "array",
                "items": decision,
            },
        }
    )

    return object_schema(
        {
            "records": {
                "type": "array",
                "items": record,
            },
        }
    )


def validate_response(result: dict, records: list[dict], taxonomy: list[dict]) -> None:
    answers = result["records"]

    expected_sources = [record["source"] for record in records]
    actual_sources = [answer["source"] for answer in answers]

    if actual_sources != expected_sources:
        raise ValueError("Response records do not match input order and sources")

    exclusive = {label["id"] for label in taxonomy if label.get("exclusive", False)}

    for record, answer in zip(records, answers, strict=True):
        decisions = answer["decisions"]
        indices = [decision["unit_index"] for decision in decisions]

        if indices != list(range(len(record["units"]))):
            raise ValueError(f"{record['source']}: invalid unit indices")

        for decision in decisions:
            labels = decision["labels"]
            location = f"{record['source']} unit {decision['unit_index']}"

            if not labels or len(labels) != len(set(labels)):
                raise ValueError(f"{location}: empty or duplicate labels")

            if len(labels) > 1 and exclusive.intersection(labels):
                raise ValueError(f"{location}: exclusive label must stand alone")

            if not decision["evidence"].strip():
                raise ValueError(f"{location}: empty evidence")
