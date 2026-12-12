"""Headless Postgres Q&A using schema + SQL tools (for schedules)."""

from __future__ import annotations

import json
from typing import Any

from langchain_core.messages import HumanMessage, SystemMessage
from pydantic import BaseModel, Field
from sqlalchemy.engine import Engine

from app.connectors.postgres_connector import (
    PostgresConnectorError,
    list_schema,
    run_readonly_query,
)
from app.data_sources.sql_charts import chart_from_sql_rows
from app.llm.provider import get_chat_model

SQL_SYSTEM = """You write a single read-only Postgres SELECT (or WITH…SELECT) to answer the question.
Use only tables/columns from the schema. Prefer aggregates and LIMIT. No DDL/DML."""


class SqlPlan(BaseModel):
    sql: str = Field(description="Single read-only SELECT statement")
    rationale: str = Field(default="", description="Why this query")


class SqlAnswer(BaseModel):
    answer: str = Field(description="Markdown answer grounded in the query result")
    title: str = Field(description="Short report item title")


def schema_catalog(engine: Engine) -> list[dict[str, Any]]:
    return list_schema(engine)


def run_sql_question(
    engine: Engine, *, question: str, schema: list[dict[str, Any]] | None = None
) -> dict[str, Any]:
    """Plan SQL → execute → synthesize answer + chart (bar/line/pie/table)."""
    tables = schema if schema is not None else schema_catalog(engine)
    llm = get_chat_model(temperature=0)
    plan: SqlPlan = llm.with_structured_output(SqlPlan).invoke(
        [
            SystemMessage(content=SQL_SYSTEM),
            HumanMessage(
                content=json.dumps(
                    {"question": question, "schema": tables}, default=str
                )
            ),
        ]
    )
    try:
        query_result = run_readonly_query(engine, plan.sql)
    except PostgresConnectorError as exc:
        return {
            "answer": f"Could not run SQL: {exc}",
            "title": question[:80],
            "question": question,
            "chart": chart_from_sql_rows(
                title="Error", question=question, columns=[], rows=[]
            ),
            "explorer_code": plan.sql,
            "error": str(exc),
        }

    answer_model: SqlAnswer = llm.with_structured_output(SqlAnswer).invoke(
        [
            SystemMessage(
                content=(
                    "Write a concise markdown answer from the SQL result. "
                    "Do not invent numbers. Do not paste large raw tables; "
                    "summarize the insight (a chart will visualize the data)."
                )
            ),
            HumanMessage(
                content=json.dumps(
                    {
                        "question": question,
                        "sql": query_result.get("sql"),
                        "result": {
                            "columns": query_result.get("columns"),
                            "rows": (query_result.get("rows") or [])[:40],
                            "row_count": query_result.get("row_count"),
                        },
                        "rationale": plan.rationale,
                    },
                    default=str,
                )
            ),
        ]
    )
    title = answer_model.title or question[:80]
    columns = [str(c) for c in (query_result.get("columns") or [])]
    rows = list(query_result.get("rows") or [])
    return {
        "answer": answer_model.answer,
        "title": title,
        "question": question,
        "chart": chart_from_sql_rows(
            title=title,
            question=question,
            columns=columns,
            rows=rows,
        ),
        "explorer_code": str(query_result.get("sql") or plan.sql),
        "error": "",
        "query_result": query_result,
    }
