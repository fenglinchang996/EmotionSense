from dataclasses import dataclass
from pathlib import Path
from typing import Protocol


@dataclass(frozen=True)
class RunnerSpec:
    runner: str
    model: str
    reasoning: str | None = None

    def to_labeler(self) -> dict[str, str | None]:
        return {
            "kind": "llm",
            "runner": self.runner,
            "model": self.model,
            "reasoning": self.reasoning,
        }


class Runner(Protocol):
    spec: RunnerSpec

    def run_batch(self, prompt: str, schema: dict, batch_dir: Path) -> dict: ...
