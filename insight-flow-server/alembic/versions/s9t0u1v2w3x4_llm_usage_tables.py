"""Create llm_usage_runs and llm_usage_events

Revision ID: s9t0u1v2w3x4
Revises: r8s9t0u1v2w3
Create Date: 2026-12-09 14:20:00.000000
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "s9t0u1v2w3x4"
down_revision: Union[str, Sequence[str], None] = "r8s9t0u1v2w3"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "llm_usage_runs",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("run_id", sa.String(length=64), nullable=False),
        sa.Column("user_id", sa.UUID(), nullable=False),
        sa.Column("conversation_id", sa.UUID(), nullable=True),
        sa.Column("message_id", sa.UUID(), nullable=True),
        sa.Column("ask_path", sa.String(length=32), nullable=False),
        sa.Column("primary_provider", sa.String(length=32), nullable=True),
        sa.Column("primary_model", sa.String(length=128), nullable=True),
        sa.Column("chat_call_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("embed_call_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("input_tokens", sa.Integer(), nullable=True),
        sa.Column("output_tokens", sa.Integer(), nullable=True),
        sa.Column("total_tokens", sa.Integer(), nullable=True),
        sa.Column("estimated_cost_usd", sa.Numeric(12, 6), nullable=True),
        sa.Column("server_cost_usd", sa.Numeric(12, 6), nullable=True),
        sa.Column("byok_cost_usd", sa.Numeric(12, 6), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(
            ["conversation_id"], ["conversations.id"], ondelete="SET NULL"
        ),
        sa.ForeignKeyConstraint(
            ["message_id"], ["conversation_messages.id"], ondelete="SET NULL"
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_llm_usage_runs_run_id", "llm_usage_runs", ["run_id"])
    op.create_index("ix_llm_usage_runs_user_id", "llm_usage_runs", ["user_id"])
    op.create_index(
        "ix_llm_usage_runs_conversation_id", "llm_usage_runs", ["conversation_id"]
    )
    op.create_index("ix_llm_usage_runs_message_id", "llm_usage_runs", ["message_id"])
    op.create_index("ix_llm_usage_runs_ask_path", "llm_usage_runs", ["ask_path"])
    op.create_index("ix_llm_usage_runs_created_at", "llm_usage_runs", ["created_at"])
    op.create_index(
        "ix_llm_usage_runs_user_created",
        "llm_usage_runs",
        ["user_id", "created_at"],
    )

    op.create_table(
        "llm_usage_events",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("usage_run_id", sa.UUID(), nullable=False),
        sa.Column("run_id", sa.String(length=64), nullable=False),
        sa.Column("user_id", sa.UUID(), nullable=False),
        sa.Column("conversation_id", sa.UUID(), nullable=True),
        sa.Column("message_id", sa.UUID(), nullable=True),
        sa.Column("call_kind", sa.String(length=16), nullable=False),
        sa.Column("provider", sa.String(length=32), nullable=False),
        sa.Column("model", sa.String(length=128), nullable=False),
        sa.Column("key_source", sa.String(length=16), nullable=False),
        sa.Column("input_tokens", sa.Integer(), nullable=True),
        sa.Column("output_tokens", sa.Integer(), nullable=True),
        sa.Column("total_tokens", sa.Integer(), nullable=True),
        sa.Column("estimated_cost_usd", sa.Numeric(12, 6), nullable=True),
        sa.Column("latency_ms", sa.Integer(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["usage_run_id"], ["llm_usage_runs.id"], ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(
            ["conversation_id"], ["conversations.id"], ondelete="SET NULL"
        ),
        sa.ForeignKeyConstraint(
            ["message_id"], ["conversation_messages.id"], ondelete="SET NULL"
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_llm_usage_events_usage_run_id", "llm_usage_events", ["usage_run_id"]
    )
    op.create_index("ix_llm_usage_events_run_id", "llm_usage_events", ["run_id"])
    op.create_index("ix_llm_usage_events_user_id", "llm_usage_events", ["user_id"])
    op.create_index(
        "ix_llm_usage_events_conversation_id",
        "llm_usage_events",
        ["conversation_id"],
    )
    op.create_index("ix_llm_usage_events_call_kind", "llm_usage_events", ["call_kind"])
    op.create_index("ix_llm_usage_events_provider", "llm_usage_events", ["provider"])
    op.create_index(
        "ix_llm_usage_events_key_source", "llm_usage_events", ["key_source"]
    )
    op.create_index(
        "ix_llm_usage_events_created_at", "llm_usage_events", ["created_at"]
    )
    op.create_index(
        "ix_llm_usage_events_user_created",
        "llm_usage_events",
        ["user_id", "created_at"],
    )


def downgrade() -> None:
    op.drop_table("llm_usage_events")
    op.drop_table("llm_usage_runs")
