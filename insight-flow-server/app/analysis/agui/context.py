"""Shared run context passed between AG-UI stream helpers."""

from __future__ import annotations

import threading
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any
from uuid import UUID

from ag_ui.core.types import RunAgentInput
from fastapi import Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.models import User
from app.analysis.agui.steps import StepTracker


@dataclass
class AguiRunContext:
    session: AsyncSession
    user: User
    input_data: RunAgentInput
    request: Request | None
    encode: Callable[[Any], str]
    tracker: StepTracker
    cancel_event: threading.Event
    run_id: str
    thread_id: str
    resume_value: Any | None
    is_resume: bool
    docs: list[Any] = field(default_factory=list)
    primary: Any | None = None
    frame_inputs: list[Any] = field(default_factory=list)
    conversation: Any | None = None
    conversation_id: UUID | None = None
    question: str = ""
    asked_questions: list[str] = field(default_factory=list)
    include_data_handling: bool = True
    created_new: bool = False
    final_state: dict[str, Any] = field(default_factory=dict)
    merged_ui_state: dict[str, Any] = field(default_factory=dict)
    interrupt_payload: dict[str, Any] | None = None
    # Set when a helper already emitted RunFinished (e.g. user stop).
    run_completed: bool = False
    # Evidence reuse finished successfully (False → fall through to full CSV run).
    reuse_completed: bool = False
    # Prepended to streamed + persisted synthesizer answer (e.g. reuse note).
    answer_prefix: str = ""
    # Optional per-ask LLM override from forwardedProps.
    llm_provider: str | None = None
    llm_model: str | None = None
    # Decrypted user BYOK for this run (never logged / never in SSE).
    llm_api_key: str | None = None
    llm_extras: dict[str, str] = field(default_factory=dict)
    llm_keys_by_provider: dict[str, tuple[str, dict[str, str]]] = field(
        default_factory=dict
    )

    @property
    def document_ids(self) -> list[str]:
        return [str(d.id) for d in self.docs]

    @property
    def filenames(self) -> list[str]:
        return [d.filename for d in self.docs]
