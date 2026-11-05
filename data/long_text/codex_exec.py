import json
import subprocess
from pathlib import Path

from data.long_text.response import validate_response


def run_codex(
    prompt: str,
    schema: dict,
    batch_dir: Path,
    *,
    model: str = "gpt-6-sol",
    reasoning: str = "medium",
) -> None:
    batch_dir = batch_dir.resolve()
    batch_dir.mkdir(parents=True, exist_ok=True)

    work_dir = batch_dir / "work_dir"
    work_dir.mkdir(exist_ok=True)

    response_path = batch_dir / "response.json"
    response_path.unlink(missing_ok=True)

    schema_path = batch_dir / "schema.json"
    schema_path.write_text(json.dumps(schema, ensure_ascii=False), encoding="utf-8")

    command = [
        "codex",
        "-a",
        "never",
        "exec",
        "--ignore-user-config",
        "--model",
        model,
        "-c",
        f"model_reasoning_effort={json.dumps(reasoning)}",
        "-c",
        "project_doc_max_bytes=0",
        "--sandbox",
        "read-only",
        "--skip-git-repo-check",
        "--ephemeral",
        "--json",
        "--output-schema",
        str(schema_path),
        "--output-last-message",
        str(batch_dir / "response.json"),
        "-",
    ]

    with (
        (batch_dir / "events.jsonl").open("w", encoding="utf-8") as events,
        (batch_dir / "stderr.log").open("w", encoding="utf-8") as errors,
    ):
        subprocess.run(
            command,
            cwd=work_dir,
            input=prompt,
            text=True,
            encoding="utf-8",
            stdout=events,
            stderr=errors,
            check=True,
            timeout=600,
        )


def validate_events(path: Path) -> None:
    last_type = None

    with path.open(encoding="utf-8") as events:
        for line in events:
            event = json.loads(line)
            last_type = event["type"]

            if last_type in {"thread.started", "turn.started", "turn.completed"}:
                continue

            if last_type in {"item.started", "item.updated", "item.completed"}:
                item_type = event["item"]["type"]
                if item_type in {"reasoning", "agent_message", "error"}:
                    continue
                raise ValueError(f"Unexpected Codex item: {item_type}")

            raise ValueError(f"Unexpected Codex event: {event}")

    if last_type != "turn.completed":
        raise ValueError("Codex turn did not complete")


def read_batch_result(
    batch_dir: Path, records: list[dict], taxonomy: list[dict]
) -> dict:
    validate_events(batch_dir / "events.jsonl")

    with (batch_dir / "response.json").open(encoding="utf-8") as file:
        result = json.load(file)

    validate_response(result, records, taxonomy)
    return result
