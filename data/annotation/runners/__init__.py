from data.annotation.runners.base import Runner, RunnerSpec
from data.annotation.runners.codex import CodexRunner

RUNNERS = {
    CodexRunner.name: CodexRunner,
}
RUNNER_NAMES = tuple(RUNNERS)


def create_runner(
    name: str,
    *,
    model: str | None = None,
    reasoning: str | None = None,
) -> Runner:
    runner_cls = RUNNERS.get(name)
    if runner_cls is None:
        raise ValueError(f"Unsupported runner: {name}")
    return runner_cls(model=model, reasoning=reasoning)


__all__ = ["RUNNERS", "RUNNER_NAMES", "Runner", "RunnerSpec", "create_runner"]
