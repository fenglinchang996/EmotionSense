import argparse
import json
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from hashlib import sha256
from itertools import islice
from pathlib import Path

from data.annotation.candidates import write_batch_candidates
from data.annotation.codex_exec import read_batch_result, run_codex
from data.annotation.labels import load_taxonomy
from data.annotation.prompt import build_prompt
from data.annotation.response import build_response_schema

ROOT = Path(__file__).resolve().parents[2]
RUNNERS = ("codex",)


def task_directory(dataset: str) -> Path:
    return ROOT / "data" / "sources" / dataset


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
    runner: str = "codex",
    model: str = "gpt-6.2-sol",
    reasoning: str = "medium",
    taxonomy_version: str = "fine",
) -> Path:
    if batch_size < 1:
        raise ValueError("batch_size must be positive")
    if runner not in RUNNERS:
        raise ValueError(f"Unsupported runner: {runner}")

    task_dir = task_directory(dataset)
    taxonomy_dir = ROOT / "taxonomy"

    prepared = (task_dir / "prepared.jsonl").read_bytes()
    records = [json.loads(line) for line in prepared.splitlines()]
    taxonomy = load_taxonomy(taxonomy_dir / f"taxonomy-{taxonomy_version}.jsonl")
    rule_files = {
        "common": "annotation-rules.md",
        "article": "annotation-rules-article.md",
        "dialogue": "annotation-rules-dialogue.md",
        "short_text": "annotation-rules-short-text.md",
    }
    rules = {
        kind: (taxonomy_dir / filename).read_text(encoding="utf-8")
        for kind, filename in rule_files.items()
    }

    run_dir = task_dir / "annotation_runs" / run_name
    run_dir.mkdir(parents=True)
    write_json(run_dir / "taxonomy.json", taxonomy)
    for kind, filename in rule_files.items():
        (run_dir / filename).write_text(rules[kind], encoding="utf-8")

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
            "runner": runner,
            "model": model,
            "reasoning": reasoning,
            "taxonomy_version": taxonomy_version,
            "prepared_sha256": sha256(prepared).hexdigest(),
            "batch_size": batch_size,
            "batches": batches,
        },
    )
    return run_dir


def run_batches(
    run_dir: Path, *, max_batches: int | None = None, workers: int = 1
) -> None:
    config = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))
    runner = config.get("runner", "codex")
    if runner not in RUNNERS:
        raise ValueError(f"Unsupported runner: {runner}")
    taxonomy = json.loads((run_dir / "taxonomy.json").read_text(encoding="utf-8"))
    schema = build_response_schema(taxonomy)

    def run_one(batch_dir: Path) -> None:
        records = json.loads((batch_dir / "input.json").read_text(encoding="utf-8"))
        prompt = (batch_dir / "prompt.txt").read_text(encoding="utf-8")

        print(f"{batch_dir.name}: 標註 {len(records)} 段對話")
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
            runner=runner,
            model=config["model"],
            reasoning=config["reasoning"],
            taxonomy_version=config["taxonomy_version"],
        )
        print(f"{batch_dir.name}: 已完成", flush=True)

    pending = []
    for name in config["batches"]:
        batch_dir = run_dir / name
        if (batch_dir / "candidate.jsonl").is_file():
            print(f"{name}: 已完成，跳過")
            continue
        pending.append(batch_dir)
        if max_batches is not None and len(pending) >= max_batches:
            break

    if workers == 1:
        for batch_dir in pending:
            run_one(batch_dir)
        return

    remaining = iter(pending)
    with ThreadPoolExecutor(max_workers=workers) as pool:
        active = {
            pool.submit(run_one, batch_dir) for batch_dir in islice(remaining, workers)
        }
        while active:
            finished, active = wait(active, return_when=FIRST_COMPLETED)
            for job in finished:
                job.result()
            for batch_dir in islice(remaining, len(finished)):
                active.add(pool.submit(run_one, batch_dir))


def main() -> None:
    parser = argparse.ArgumentParser(description="長文本批次標註")
    commands = parser.add_subparsers(dest="command", required=True)

    start = commands.add_parser("start", help="建立並執行新的 run")
    resume = commands.add_parser("resume", help="繼續執行既有的 run")

    for command in (start, resume):
        command.add_argument("dataset")
        command.add_argument("run_name")
        command.add_argument("--max-batches", type=int, help="本次最多新完成幾批")
        command.add_argument(
            "--workers", type=int, default=1, help="同時執行的批次數，預設 1"
        )

    start.add_argument("--batch-size", type=int, default=argparse.SUPPRESS)
    start.add_argument("--runner", choices=RUNNERS, default=argparse.SUPPRESS)
    start.add_argument("--model", default=argparse.SUPPRESS)
    start.add_argument("--reasoning", default=argparse.SUPPRESS)
    start.add_argument("--taxonomy-version", default=argparse.SUPPRESS)

    options = vars(parser.parse_args())
    command = options.pop("command")
    max_batches = options.pop("max_batches")
    workers = options.pop("workers", 1)

    if max_batches is not None and max_batches < 1:
        parser.error("--max-batches 必須大於 0")

    if workers < 1:
        parser.error("--workers 必須大於 0")

    if command == "start":
        run_dir = create_run(**options)
    else:
        run_dir = (
            task_directory(options["dataset"]) / "annotation_runs" / options["run_name"]
        )
        if not (run_dir / "run.json").is_file():
            parser.error(f"找不到可執行的 run：{run_dir}")

    run_batches(run_dir, max_batches=max_batches, workers=workers)


if __name__ == "__main__":
    main()
