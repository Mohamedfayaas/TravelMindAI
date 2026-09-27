"""Add error_logs table for admin diagnostic viewing.

Revision ID: 0007_add_error_logs
Revises: 0006_add_collaboration
Create Date: 2026-08-04 00:00:00.000000
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy import inspect

# revision identifiers, used by Alembic.
revision: str = "0007_add_error_logs"
down_revision: Union[str, None] = "0006_add_collaboration"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    if "error_logs" not in set(inspect(op.get_bind()).get_table_names()):
        op.create_table(
            "error_logs",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("level", sa.String(length=32), nullable=False),
            sa.Column("message", sa.Text(), nullable=False),
            sa.Column("metadata", sa.String(length=2000), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.utc_timestamp()),
        )


def downgrade() -> None:
    op.drop_table("error_logs")
