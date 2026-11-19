"""Add empty_fill_strategy and empty_fill_value on document_columns

Revision ID: g7h8i9j0k1l2
Revises: a1b2c3d4e5f6
Create Date: 2026-11-19 16:30:00.000000
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "g7h8i9j0k1l2"
down_revision: Union[str, Sequence[str], None] = "a1b2c3d4e5f6"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "document_columns",
        sa.Column(
            "empty_fill_strategy",
            sa.String(length=32),
            nullable=False,
            server_default="leave",
        ),
    )
    op.add_column(
        "document_columns",
        sa.Column("empty_fill_value", sa.Text(), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("document_columns", "empty_fill_value")
    op.drop_column("document_columns", "empty_fill_strategy")
