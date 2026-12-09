"""Add chart_id + document provenance on report_items

Revision ID: p6q7r8s9t0u1
Revises: o5p6q7r8s9t0
Create Date: 2026-12-09 12:00:00.000000
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "p6q7r8s9t0u1"
down_revision: Union[str, Sequence[str], None] = "o5p6q7r8s9t0"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "report_items",
        sa.Column("chart_id", sa.String(length=255), nullable=True),
    )
    op.add_column(
        "report_items",
        sa.Column("document_id", postgresql.UUID(as_uuid=True), nullable=True),
    )
    op.add_column(
        "report_items",
        sa.Column("document_name", sa.String(length=512), nullable=True),
    )
    op.create_foreign_key(
        "fk_report_items_document_id",
        "report_items",
        "documents",
        ["document_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_index(
        "ix_report_items_document_id",
        "report_items",
        ["document_id"],
    )
    op.create_index(
        "uq_report_items_report_message_chart",
        "report_items",
        ["report_id", "message_id", "chart_id"],
        unique=True,
        postgresql_where=sa.text(
            "message_id IS NOT NULL AND chart_id IS NOT NULL"
        ),
    )


def downgrade() -> None:
    op.drop_index(
        "uq_report_items_report_message_chart",
        table_name="report_items",
    )
    op.drop_index("ix_report_items_document_id", table_name="report_items")
    op.drop_constraint(
        "fk_report_items_document_id",
        "report_items",
        type_="foreignkey",
    )
    op.drop_column("report_items", "document_name")
    op.drop_column("report_items", "document_id")
    op.drop_column("report_items", "chart_id")
