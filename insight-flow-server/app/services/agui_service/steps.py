"""AG-UI step lifecycle: keep STEP_STARTED / STEP_FINISHED paired."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from ag_ui.core import CustomEvent, StepFinishedEvent, StepStartedEvent

from app.agents.nodes import route_after_critic

# Order matches the LangGraph CSV Q&A pipeline. StepStarted is emitted for the
# *upcoming* node so the UI can show which agent is working during LLM calls.
PIPELINE_STEPS = (
    "data_prep",
    "discovery",
    "planner",
    "approval_gate",
    "csv_explorer",
    "critic",
    "synthesizer",
)

STEP_PROGRESS_DETAIL = {
    "discovery": "Reading STEP 0 profiles into schema…",
    "planner": "Calling the planner model…",
    "approval_gate": "Estimating scope for approval…",
    "csv_explorer": "Generating and running pandas…",
    "critic": "Verifying result vs question…",
    "synthesizer": "Writing the answer…",
}

EncodeFn = Callable[[Any], str]


class StepTracker:
    """Keep AG-UI STEP_STARTED / STEP_FINISHED paired for the JS verifier.

    @ag-ui/client rejects STEP_FINISHED for a step that was never started, and
    rejects a second STEP_STARTED while the same step is still open. Critic
    revisions re-enter csv_explorer, so that step must be re-opened explicitly.
    """

    def __init__(self, encode: EncodeFn) -> None:
        self._encode = encode
        self.open: set[str] = set()

    def start(self, name: str, *, detail: str | None = None) -> list[str]:
        out: list[str] = []
        if name in self.open:
            if detail:
                out.append(
                    self._encode(
                        CustomEvent(
                            name="step_progress",
                            value={"step": name, "detail": detail},
                        )
                    )
                )
            return out
        self.open.add(name)
        out.append(self._encode(StepStartedEvent(step_name=name)))
        if detail:
            out.append(
                self._encode(
                    CustomEvent(
                        name="step_progress",
                        value={"step": name, "detail": detail},
                    )
                )
            )
        return out

    def finish(
        self, name: str, *, metadata: dict[str, Any] | None = None
    ) -> list[str]:
        out: list[str] = []
        if name not in self.open:
            out.extend(self.start(name))
        self.open.discard(name)
        out.append(
            self._encode(
                StepFinishedEvent(step_name=name, metadata=metadata or None)
            )
        )
        return out

    def close_all(self, *, detail: str = "Closed") -> list[str]:
        out: list[str] = []
        for name in list(self.open):
            out.extend(self.finish(name, metadata={"detail": detail}))
        return out


def next_pipeline_step(node_name: str, node_state: dict[str, Any]) -> str | None:
    """Which STEP_STARTED to emit after a graph node finishes."""
    if node_name == "critic":
        decision = route_after_critic(node_state)  # type: ignore[arg-type]
        if decision == "csv_explorer":
            return "csv_explorer"
        if decision == "end":
            return None
        return "synthesizer"
    try:
        idx = PIPELINE_STEPS.index(node_name)
    except ValueError:
        return None
    if 0 <= idx < len(PIPELINE_STEPS) - 1:
        return PIPELINE_STEPS[idx + 1]
    return None
