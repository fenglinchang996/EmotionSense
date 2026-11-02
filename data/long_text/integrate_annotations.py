"""Select complete annotation records and join them to current prepared sequences."""

import argparse
import json
import os
import tempfile
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def read_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def write_jsonl(path: Path, rows: list[dict]) -> None:
    content = "".join(
        json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n"
        for row in rows
    ).encode("utf-8")
    if path.exists() and path.read_bytes() == content:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(
        dir=path.parent, suffix=".jsonl.tmp", delete=False
    ) as stream:
        temporary = Path(stream.name)
        stream.write(content)
    try:
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def snapshot_key(row: dict) -> str:
    return json.dumps(
        {key: row[key] for key in ("source", "kind", "units")},
        ensure_ascii=False,
        sort_keys=True,
    )


def validate_snapshot(row: dict) -> None:
    source = row["source"]
    if set(source) != {"dataset", "record_id"} or any(
        not isinstance(v, str) or not v.strip() for v in source.values()
    ):
        raise ValueError("Invalid source")
    if (
        row["kind"] not in ("article", "dialogue", "short_text")
        or not isinstance(row["units"], list)
        or not row["units"]
    ):
        raise ValueError("Invalid kind or empty units")
    for unit in row["units"]:
        if (
            set(unit) != {"text", "speaker_id"}
            or not isinstance(unit["text"], str)
            or not unit["text"].strip()
        ):
            raise ValueError("Invalid snapshot unit")
        speaker = unit["speaker_id"]
        if speaker is not None and (
            not isinstance(speaker, str) or not speaker.strip()
        ):
            raise ValueError("Invalid speaker_id")


def validate_labeler(labeler: dict) -> None:
    if set(labeler) != {"kind", "model", "reasoning"} or labeler["kind"] not in (
        "human",
        "llm",
    ):
        raise ValueError("Invalid labeler")
    for field in ("model", "reasoning"):
        if labeler[field] is not None and (
            not isinstance(labeler[field], str) or not labeler[field].strip()
        ):
            raise ValueError("Invalid labeler setting")
    if labeler["kind"] == "human" and (
        labeler["model"] is not None or labeler["reasoning"] is not None
    ):
        raise ValueError("Human labeler must have null model and reasoning")
    if labeler["kind"] == "llm" and not labeler["model"]:
        raise ValueError("LLM labeler requires model")


def read_candidates(directory: Path):
    for path in sorted(directory.glob("*.jsonl")):
        for number, row in enumerate(read_jsonl(path), 1):
            try:
                required = {
                    "source",
                    "kind",
                    "units",
                    "taxonomy_version",
                    "labeler",
                    "verified",
                    "recorded_at",
                    "change_reason",
                    "decisions",
                }
                if set(row) != required:
                    raise ValueError("Invalid or missing candidate fields")
                validate_snapshot(row)
                validate_labeler(row["labeler"])
                if (
                    type(row["verified"]) is not bool
                    or not isinstance(row["taxonomy_version"], str)
                    or not row["taxonomy_version"].strip()
                ):
                    raise ValueError("Invalid verified or taxonomy_version")
                if (
                    not isinstance(row["change_reason"], str)
                    or not row["change_reason"].strip()
                ):
                    raise ValueError("Missing change_reason")
                if not isinstance(row["recorded_at"], str) or not row[
                    "recorded_at"
                ].endswith("Z"):
                    raise ValueError("recorded_at must be UTC")
                stamp = datetime.fromisoformat(
                    row["recorded_at"].replace("Z", "+00:00")
                )
                if stamp.tzinfo is None:
                    raise ValueError("recorded_at needs timezone")
                decisions = row["decisions"]
                if not isinstance(decisions, list) or len(decisions) != len(
                    row["units"]
                ):
                    raise ValueError("Candidate must label every unit")
                indices = []
                for decision in decisions:
                    if not {
                        "unit_index",
                        "labels",
                    } <= decision.keys() or decision.keys() - {
                        "unit_index",
                        "labels",
                        "evidence",
                    }:
                        raise ValueError("Invalid decision fields")
                    index, labels = decision["unit_index"], decision["labels"]
                    if (
                        type(index) is not int
                        or not isinstance(labels, list)
                        or not labels
                        or any(not isinstance(v, str) or not v for v in labels)
                        or len(set(labels)) != len(labels)
                    ):
                        raise ValueError("Invalid unit_index or labels")
                    indices.append(index)
                    if row["labeler"]["kind"] == "llm" or "evidence" in decision:
                        if (
                            not isinstance(decision.get("evidence"), str)
                            or not decision["evidence"].strip()
                        ):
                            raise ValueError("Missing evidence")
                if sorted(indices) != list(range(len(row["units"]))):
                    raise ValueError("Missing or duplicate unit_index")
            except (KeyError, TypeError, AttributeError, ValueError) as error:
                raise ValueError(f"{path}:{number}: {error}") from error
            yield row, stamp


def integrate(
    prepared: Path,
    candidates: Path,
    output: Path,
    taxonomy_version: str,
    labeler: dict,
    taxonomy_path: Path,
) -> dict:
    validate_labeler(labeler)
    if output.resolve() in {
        prepared.resolve(),
        taxonomy_path.resolve(),
    } or output.resolve().is_relative_to(candidates.resolve()):
        raise ValueError("Output must differ from inputs")
    taxonomy = read_jsonl(taxonomy_path)
    labels = {row["id"]: row for row in taxonomy}
    if not labels or len(labels) != len(taxonomy):
        raise ValueError("Empty taxonomy or duplicate labels")
    latest, timestamps = {}, {}
    for row, stamp in read_candidates(candidates):
        if row["taxonomy_version"] != taxonomy_version or row["labeler"] != labeler:
            continue
        for decision in row["decisions"]:
            chosen = decision["labels"]
            if any(label not in labels for label in chosen) or (
                len(chosen) > 1
                and any(labels[label].get("exclusive", False) for label in chosen)
            ):
                raise ValueError(f"{row['source']}: invalid taxonomy labels")
        key = snapshot_key(row)
        previous = timestamps.get((key, stamp))
        if previous is not None and (
            previous["decisions"] != row["decisions"]
            or previous["verified"] != row["verified"]
        ):
            raise ValueError(f"{row['source']}: conflicting decisions at the same time")
        timestamps[key, stamp] = row
        if key not in latest or stamp > latest[key][0]:
            latest[key] = (stamp, row)
    result, seen = [], set()
    for row in read_jsonl(prepared):
        validate_snapshot(row)
        if set(row) - {"source", "kind", "units", "source_split"} or (
            "source_split" in row
            and row["source_split"] not in ("train", "dev", "test")
        ):
            raise ValueError("Invalid prepared fields or split")
        identity = (row["source"]["dataset"], row["source"]["record_id"])
        if identity in seen:
            raise ValueError(f"Duplicate prepared source: {identity}")
        seen.add(identity)
        key = snapshot_key(row)
        if key not in latest:
            raise ValueError(
                f"{identity}: no complete annotation for selected labeler/taxonomy and snapshot"
            )
        selected = latest[key][1]
        decisions = {d["unit_index"]: d for d in selected["decisions"]}
        merged = {
            **row,
            **{
                k: selected[k]
                for k in (
                    "taxonomy_version",
                    "labeler",
                    "verified",
                    "recorded_at",
                    "change_reason",
                )
            },
        }
        merged["units"] = [
            {**unit, **{k: v for k, v in decisions[i].items() if k != "unit_index"}}
            for i, unit in enumerate(row["units"])
        ]
        result.append(merged)
    if not result:
        raise ValueError("Prepared data is empty")
    write_jsonl(output, result)
    return {"records": len(result), "units": sum(len(row["units"]) for row in result)}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset")
    parser.add_argument("--taxonomy-version", required=True)
    parser.add_argument("--taxonomy", type=Path)
    parser.add_argument(
        "--labeler", required=True, help="JSON object with kind, model, reasoning"
    )
    args = parser.parse_args()
    if Path(args.dataset).name != args.dataset or args.dataset in (".", ".."):
        parser.error("Invalid dataset")
    directory = ROOT / "data" / "sources" / args.dataset / "long_text"
    taxonomy = (
        args.taxonomy or ROOT / "taxonomy" / f"taxonomy-{args.taxonomy_version}.jsonl"
    )
    print(
        json.dumps(
            integrate(
                directory / "prepared.jsonl",
                directory / "annotations_candidate",
                directory / "annotations.jsonl",
                args.taxonomy_version,
                json.loads(args.labeler),
                taxonomy,
            ),
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
