"""Suggest report questions from an introspected Postgres schema."""

from __future__ import annotations

import json
from typing import Any
from uuid import UUID

from fastapi import HTTPException, status
from langchain_core.messages import HumanMessage, SystemMessage
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.models import User
from app.data_sources.connection import engine_for_data_source
from app.data_sources.schemas import SuggestQuestionsResponse
from app.data_sources.service import _owned as owned_data_source
from app.data_sources.sql_qa import schema_catalog
from app.llm.provider import get_chat_model

SCHEMA_SUGGEST_SYSTEM = """Suggest practical analytics questions for a Postgres schema.
Return questions a business user would schedule for a recurring report.
Prefer aggregates, trends, and rankings. No SQL in the question text.
Use table profiles (row counts, null rates, sample values) when present."""


class SchemaSuggestionBatch(BaseModel):
    questions: list[str] = Field(default_factory=list, max_length=8)


def _tables_for_suggest(source_schema_cache: dict[str, Any] | None, live: list[dict[str, Any]]) -> list[dict[str, Any]]:
    cached = (source_schema_cache or {}).get("tables")
    if isinstance(cached, list) and cached:
        slim: list[dict[str, Any]] = []
        for table in cached[:25]:
            if not isinstance(table, dict):
                continue
            columns = []
            for column in (table.get("columns") or [])[:12]:
                if not isinstance(column, dict):
                    continue
                columns.append(
                    {
                        "name": column.get("name"),
                        "data_type": column.get("data_type"),
                        "null_fraction": column.get("null_fraction"),
                        "distinct_count": column.get("distinct_count"),
                        "min_value": column.get("min_value"),
                        "max_value": column.get("max_value"),
                        "sample_values": (column.get("sample_values") or [])[:3],
                    }
                )
            slim.append(
                {
                    "name": table.get("name"),
                    "row_count": table.get("row_count"),
                    "profiled": table.get("profiled"),
                    "columns": columns,
                }
            )
        if slim:
            return slim
    return live[:25]


async def suggest_questions(
    session: AsyncSession, *, user: User, data_source_id: UUID
) -> SuggestQuestionsResponse:
    source = await owned_data_source(
        session, user=user, data_source_id=data_source_id
    )
    engine = engine_for_data_source(source)
    try:
        live_tables: list[dict[str, Any]] = schema_catalog(engine)
        tables = _tables_for_suggest(source.schema_cache, live_tables)
        if not tables:
            return SuggestQuestionsResponse(questions=[])
        llm = get_chat_model(temperature=0.3)
        batch: SchemaSuggestionBatch = llm.with_structured_output(
            SchemaSuggestionBatch
        ).invoke(
            [
                SystemMessage(content=SCHEMA_SUGGEST_SYSTEM),
                HumanMessage(
                    content=json.dumps(
                        {
                            "data_source": source.name,
                            "tables": tables,
                            "count": 5,
                        },
                        default=str,
                    )
                ),
            ]
        )
        out: list[str] = []
        for question in batch.questions:
            text = (question or "").strip()
            if text and text not in out:
                out.append(text)
            if len(out) >= 5:
                break
        return SuggestQuestionsResponse(questions=out)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Could not suggest questions: {exc}",
        ) from exc
    finally:
        engine.dispose()
