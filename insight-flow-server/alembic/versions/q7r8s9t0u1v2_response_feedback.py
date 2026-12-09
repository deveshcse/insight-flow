"""Create response_feedback table

Revision ID: q7r8s9t0u1v2
Revises: p6q7r8s9t0u1
Create Date: 2026-12-09 13:20:00.000000
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "q7r8s9t0u1v2"
down_revision: Union[str, Sequence[str], None] = "p6q7r8s9t0u1"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "response_feedback",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column(
            "conversation_id", postgresql.UUID(as_uuid=True), nullable=False
        ),
        sa.Column("message_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("reason", sa.String(length=64), nullable=False),
        sa.Column("reason_text", sa.Text(), nullable=True),
        sa.Column("comment", sa.Text(), nullable=True),
        sa.Column("answer_snapshot", sa.Text(), nullable=False),
        sa.Column("question_snapshot", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["conversation_id"], ["conversations.id"], ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(
            ["message_id"],
            ["conversation_messages.id"],
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "user_id",
            "message_id",
            name="uq_response_feedback_user_message",
        ),
    )
    op.create_index(
        op.f("ix_response_feedback_conversation_id"),
        "response_feedback",
        ["conversation_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_response_feedback_message_id"),
        "response_feedback",
        ["message_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_response_feedback_user_id"),
        "response_feedback",
        ["user_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(
        op.f("ix_response_feedback_user_id"), table_name="response_feedback"
    )
    op.drop_index(
        op.f("ix_response_feedback_message_id"), table_name="response_feedback"
    )
    op.drop_index(
        op.f("ix_response_feedback_conversation_id"),
        table_name="response_feedback",
    )
    op.drop_table("response_feedback")
