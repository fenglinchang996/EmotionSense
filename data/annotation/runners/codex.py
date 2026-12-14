import json
import subprocess
import time
from pathlib import Path

from data.annotation.runners.base import RunnerSpec


def is_capacity_error(path: Path) -> bool:
    lines = path.read_text(encoding="utf-8").splitlines()

    if not lines:
        return False

    try:
        event = json.loads(lines[-1])
    except json.JSONDecodeError:
        return False

    return (
        event.get("type") == "turn.failed"
        and event.get("error", {}).get("message")
        == "Selected model is at capacity. Please try a different model."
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


class CodexRunner:
    name = "codex"
    default_model = "gpt-6.2-sol"
    default_reasoning = "medium"

    def __init__(
        self,
        *,
        model: str | None = None,
        reasoning: str | None = None,
    ) -> None:
        self.spec = RunnerSpec(
            runner=self.name,
            model=self.default_model if model is None else model,
            reasoning=self.default_reasoning if reasoning is None else reasoning,
        )

    def run_batch(self, prompt: str, schema: dict, batch_dir: Path) -> dict:
        batch_dir = batch_dir.resolve()
        batch_dir.mkdir(parents=True, exist_ok=True)

        work_dir = batch_dir / "work_dir"
        work_dir.mkdir(exist_ok=True)

        response_path = batch_dir / "response.json"

        schema_path = batch_dir / "schema.json"
        schema_path.write_text(
            json.dumps(schema, ensure_ascii=False), encoding="utf-8"
        )

        command = [
            "codex",
            "-a",
            "never",
            "exec",
            "--ignore-user-config",
            "--model",
            self.spec.model,
        ]
        if self.spec.reasoning is not None:
            command.extend(
                ["-c", f"model_reasoning_effort={json.dumps(self.spec.reasoning)}"]
            )
        command.extend(
            [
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
                str(response_path),
                "-",
            ]
        )

        for attempt in range(4):
            response_path.unlink(missing_ok=True)

            try:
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
                        timeout=900,
                    )
                break

            except subprocess.CalledProcessError:
                if attempt == 3 or not is_capacity_error(batch_dir / "events.jsonl"):
                    raise

                print(
                    f"{batch_dir.name}: 模型暫時滿載，60 秒後重試（{attempt + 1}/3）",
                    flush=True,
                )
                time.sleep(60)

        validate_events(batch_dir / "events.jsonl")

        with response_path.open(encoding="utf-8") as file:
            return json.load(file)
