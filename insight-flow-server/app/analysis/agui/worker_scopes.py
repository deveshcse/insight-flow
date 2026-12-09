"""Re-bind request ContextVars inside thread-pool AG-UI workers."""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager

from app.analysis.agui.context import AguiRunContext
from app.llm.runtime import llm_override_scope
from app.usage.buffer import usage_run_scope
from app.usage.types import UsageRunBuffer


@contextmanager
def agui_thread_scopes(
    ctx: AguiRunContext,
    usage_buf: UsageRunBuffer | None,
) -> Iterator[None]:
    """Thread pools do not inherit async ContextVars — re-apply LLM + usage."""
    with (
        llm_override_scope(
            ctx.llm_provider,
            ctx.llm_model,
            api_key=ctx.llm_api_key,
            extras=ctx.llm_extras,
            keys_by_provider=ctx.llm_keys_by_provider,
        ),
        usage_run_scope(usage_buf),
    ):
        yield
