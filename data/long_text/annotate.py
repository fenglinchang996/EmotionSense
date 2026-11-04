import argparse
import json
from hashlib import sha256
from pathlib import Path

from data.long_text.candidates import write_batch_candidates
from data.long_text.codex_exec import read_batch_result, run_codex
from data.long_text.labels import load_taxonomy
from data.long_text.prompt import build_prompt
from data.long_text.response import build_response_schema

ROOT = Path(__file__).resolve().parents[2]


def task_directory(dataset: str) -> Path:
    return ROOT / "data" / "sources" / dataset / "long_text"


def write_json(path: Path, value) -> None:
    path.write_text(
        json.dumps(value, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def create_run(
    dataset: str,
    run_name: str,
    *,
    batch_size: int = 20,
    model: str = "gpt-6-sol",
    reasoning: str = "medium",
    taxonomy_version: str = "fine",
) -> Path:
    if batch_size < 1:
        raise ValueError("batch_size must be positive")

    task_dir = task_directory(dataset)
    taxonomy_dir = ROOT / "taxonomy"

    prepared = (task_dir / "prepared.jsonl").read_bytes()
    records = [json.loads(line) for line in prepared.splitlines()]
    taxonomy = load_taxonomy(taxonomy_dir / f"taxonomy-{taxonomy_version}.jsonl")
    rules = (taxonomy_dir / "annotation-rules.md").read_text(encoding="utf-8")

    run_dir = task_dir / "annotation_runs" / run_name
    run_dir.mkdir(parents=True)
    write_json(run_dir / "taxonomy.json", taxonomy)
    (run_dir / "annotation-rules.md").write_text(rules, encoding="utf-8")

    batches = []
    for start in range(0, len(records), batch_size):
        batch = records[start : start + batch_size]
        name = f"batch_{len(batches) + 1:04d}"
        batch_dir = run_dir / name
        batch_dir.mkdir()

        write_json(batch_dir / "input.json", batch)
        prompt = build_prompt(batch, taxonomy, rules)
        (batch_dir / "prompt.txt").write_text(prompt, encoding="utf-8")
        batches.append(name)

    write_json(
        run_dir / "run.json",
        {
            "model": model,
            "reasoning": reasoning,
            "taxonomy_version": taxonomy_version,
            "prepared_sha256": sha256(prepared).hexdigest(),
            "batch_size": batch_size,
            "batches": batches,
        },
    )
    return run_dir


def run_batches(run_dir: Path, *, max_batches: int | None = None) -> None:
    config = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))
    taxonomy = json.loads((run_dir / "taxonomy.json").read_text(encoding="utf-8"))
    schema = build_response_schema(taxonomy)

    completed = 0
    for name in config["batches"]:
        batch_dir = run_dir / name

        if (batch_dir / "candidate.jsonl").is_file():
            print(f"{name}: 已完成，跳過")
            continue

        records = json.loads((batch_dir / "input.json").read_text(encoding="utf-8"))
        prompt = (batch_dir / "prompt.txt").read_text(encoding="utf-8")

        print(f"{name}: 標註 {len(records)} 段對話")
        run_codex(
            prompt,
            schema,
            batch_dir,
            model=config["model"],
            reasoning=config["reasoning"],
        )
        result = read_batch_result(batch_dir, records, taxonomy)
        write_batch_candidates(
            batch_dir,
            records,
            result,
            model=config["model"],
            reasoning=config["reasoning"],
            taxonomy_version=config["taxonomy_version"],
        )
        completed += 1
        if max_batches is not None and completed >= max_batches:
            break


def main() -> None:
    parser = argparse.ArgumentParser(description="長文本批次標註")
    commands = parser.add_subparsers(dest="command", required=True)

    start = commands.add_parser("start", help="建立並執行新的 run")
    resume = commands.add_parser("resume", help="繼續執行既有的 run")

    for command in (start, resume):
        command.add_argument("dataset")
        command.add_argument("run_name")
        command.add_argument("--max-batches", type=int, help="本次最多新完成幾批")

    start.add_argument("--batch-size", type=int, default=argparse.SUPPRESS)
    start.add_argument("--model", default=argparse.SUPPRESS)
    start.add_argument("--reasoning", default=argparse.SUPPRESS)
    start.add_argument("--taxonomy-version", default=argparse.SUPPRESS)

    options = vars(parser.parse_args())
    command = options.pop("command")
    max_batches = options.pop("max_batches")

    if max_batches is not None and max_batches < 1:
        parser.error("--max-batches 必須大於 0")

    if command == "start":
        run_dir = create_run(**options)
    else:
        run_dir = (
            task_directory(options["dataset"]) / "annotation_runs" / options["run_name"]
        )
        if not (run_dir / "run.json").is_file():
            parser.error(f"找不到可續跑的 run：{run_dir}")

    run_batches(run_dir, max_batches=max_batches)


if __name__ == "__main__":
    main()
