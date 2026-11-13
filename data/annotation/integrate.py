import argparse
import json
from hashlib import sha256
from pathlib import Path

from data.annotation.annotate import ROOT, task_directory
from data.annotation.labels import (
    load_taxonomy,
    map_original_labels,
    merge_labels,
    validate_mapping,
)


def integrate_record(record, candidate, source_mapping, exclusive, *, llm_only=False):
    if candidate is not None:
        if (record["source"], record["kind"]) != (
            candidate["source"], candidate["kind"]
        ):
            raise ValueError(f"候選來源不符：{record['source']}")
        if len(record["units"]) != len(candidate["units"]):
            raise ValueError(f"候選句數不符：{record['source']}")

    units = []
    for index, unit in enumerate(record["units"]):
        original = unit.get("original_labels", [])
        labels = [] if llm_only else map_original_labels(original, source_mapping)
        merged = {**unit, "original_labels": original}

        if candidate is not None:
            answer = candidate["units"][index]
            if (unit["text"], unit["speaker_id"]) != (
                answer["text"], answer["speaker_id"]
            ):
                raise ValueError(
                    f"候選文字或說話者不符：{record['source']} unit {index}"
                )
            llm_labels = answer["llm_labels"]
            labels = (
                merge_labels(labels, llm_labels)
                if original and not llm_only
                else llm_labels
            )
            merged.update(
                llm_labels=llm_labels, llm_evidence=answer["llm_evidence"]
            )

        if not labels:
            raise ValueError(f"沒有可用標籤：{record['source']} unit {index}")
        if len(labels) > 1 and exclusive.intersection(labels):
            raise ValueError(f"互斥標籤並存：{record['source']} unit {index}")
        units.append({**merged, "labels": labels})

    row = {**record, "units": units, "verified": False}
    if candidate is not None:
        row.update(
            llm_labeler=candidate["labeler"],
            recorded_at=candidate["recorded_at"],
        )
    return row


def integrate(
    dataset: str,
    run_name: str | None,
    *,
    taxonomy_version: str | None = None,
    llm_only: bool = False,
) -> Path:
    if llm_only and run_name is None:
        raise ValueError("llm_only 必須指定 run")

    task_dir = task_directory(dataset)
    prepared = (task_dir / "prepared.jsonl").read_bytes()
    records = [json.loads(line) for line in prepared.splitlines()]

    if run_name is None:
        taxonomy_version = taxonomy_version or "fine"
        taxonomy = load_taxonomy(ROOT / "taxonomy" / f"taxonomy-{taxonomy_version}.jsonl")
        candidates = [None] * len(records)
    else:
        run_dir = task_dir / "annotation_runs" / run_name
        config = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))
        if taxonomy_version is not None and taxonomy_version != config["taxonomy_version"]:
            raise ValueError(
                f"指定 taxonomy {taxonomy_version} 與 run 的 {config['taxonomy_version']} 不符"
            )
        if sha256(prepared).hexdigest() != config["prepared_sha256"]:
            raise ValueError("prepared.jsonl 與建立 run 時不同")
        taxonomy_version = config["taxonomy_version"]
        taxonomy = json.loads((run_dir / "taxonomy.json").read_text(encoding="utf-8"))
        current_taxonomy = load_taxonomy(
            ROOT / "taxonomy" / f"taxonomy-{taxonomy_version}.jsonl"
        )
        current_ids = {label["id"] for label in current_taxonomy}
        run_ids = {label["id"] for label in taxonomy}
        if current_ids != run_ids:
            raise ValueError(
                f"Taxonomy 標籤不一致：目前新增 {sorted(current_ids - run_ids)}；"
                f"目前缺少 {sorted(run_ids - current_ids)}"
            )
        candidates = []
        for name in config["batches"]:
            path = run_dir / name / "candidate.jsonl"
            if not path.is_file():
                raise ValueError(f"批次尚未完成：{name}")
            with path.open(encoding="utf-8") as file:
                candidates.extend(json.loads(line) for line in file)

    source_mapping = {}
    if not llm_only and any(
        unit.get("original_labels") for r in records for unit in r["units"]
    ):
        source_mapping = json.loads(
            (task_dir / "label_mapping.json").read_text(encoding="utf-8")
        )
        validate_mapping(records, source_mapping, taxonomy)
    exclusive = {label["id"] for label in taxonomy if label.get("exclusive")}

    output = task_dir / "annotations.jsonl"
    temp = output.with_suffix(".jsonl.tmp")
    with temp.open("w", encoding="utf-8") as file:
        for record, candidate in zip(records, candidates, strict=True):
            if candidate is not None and candidate["taxonomy_version"] != taxonomy_version:
                raise ValueError(f"候選 taxonomy 與 run 不符：{record['source']}")
            row = integrate_record(
                record, candidate, source_mapping, exclusive, llm_only=llm_only
            )
            row["taxonomy_version"] = taxonomy_version
            if run_name is not None:
                row["run_id"] = run_name
            file.write(
                json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n"
            )
    temp.replace(output)
    return output


def main() -> None:
    parser = argparse.ArgumentParser(description="整合長文本標註")
    parser.add_argument("dataset")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--source-only", action="store_true", help="只使用來源標籤")
    mode.add_argument("--run", metavar="RUN_NAME", help="使用指定 run 的 LLM 候選")
    parser.add_argument(
        "--llm-only", action="store_true", help="搭配 --run，只使用 LLM 標籤"
    )
    parser.add_argument(
        "--taxonomy-version",
        help="純來源模式的 taxonomy（預設 fine）；LLM 模式用來核對 run 版本",
    )
    args = parser.parse_args()
    if args.llm_only and args.run is None:
        parser.error("--llm-only 必須搭配 --run")
    print(
        integrate(
            args.dataset,
            args.run,
            taxonomy_version=args.taxonomy_version,
            llm_only=args.llm_only,
        )
    )


if __name__ == "__main__":
    main()
