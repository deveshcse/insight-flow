"""AG-UI step lifecycle: keep STEP_STARTED / STEP_FINISHED paired."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from ag_ui.core import CustomEvent, StepFinishedEvent, StepStartedEvent

from app.agents.agent_decision import route_after_agent

# Tool-loop steps the UI may show (agent itself is silent).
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
    "approval_gate": "Waiting for approval…",
    "csv_explorer": "Generating and running pandas…",
    "critic": "Verifying result vs question…",
    "synthesizer": "Writing the answer…",
}

EncodeFn = Callable[[Any], str]


class StepTracker:
    """Keep AG-UI STEP_STARTED / STEP_FINISHED paired for the JS verifier."""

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


def step_after_agent(node_state: dict[str, Any]) -> str | None:
    """Map agent_action to the next visible STEP name (None = synthesizer outside)."""
    decision = route_after_agent(node_state)  # type: ignore[arg-type]
    if decision == "done":
        return None
    return decision


def next_pipeline_step(node_name: str, node_state: dict[str, Any]) -> str | None:
    """Which STEP_STARTED to emit after a graph node finishes."""
    if node_name == "agent":
        return step_after_agent(node_state)
    if node_name == "discovery":
        status = str(node_state.get("analysis_status") or "")
        if status == "blocked":
            return None
        # Agent is silent — start first tool after agent decides (handled on agent yield).
        return None
    if node_name == "approval_gate":
        return "csv_explorer"
    # Tools return to silent agent; next visible step comes from the following agent yield.
    if node_name in {"planner", "csv_explorer", "critic"}:
        return None
    return None
