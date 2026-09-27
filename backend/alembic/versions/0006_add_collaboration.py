"""Add collaboration tables for shared planning, comments, and expenses.

Revision ID: 0006_add_collaboration
Revises: 0005_add_feedback
Create Date: 2026-08-03 00:00:00.000000
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy import inspect

# revision identifiers, used by Alembic.
revision: str = "0006_add_collaboration"
down_revision: Union[str, None] = "0005_add_feedback"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    existing_tables = set(inspect(bind).get_table_names())

    if "trip_collaborators" not in existing_tables:
        op.create_table(
            "trip_collaborators",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("trip_id", sa.Integer(), sa.ForeignKey("trips.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("role", sa.Enum("viewer", "editor", name="trip_collaborator_role_enum"), nullable=False, server_default="viewer"),
            sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("1")),
            sa.Column("added_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.utc_timestamp()),
        )

    if "collaboration_comments" not in existing_tables:
        op.create_table(
            "collaboration_comments",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("trip_id", sa.Integer(), sa.ForeignKey("trips.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("itinerary_day_id", sa.Integer(), sa.ForeignKey("itinerary_days.id", ondelete="CASCADE"), nullable=True, index=True),
            sa.Column("message", sa.Text(), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.utc_timestamp()),
        )

    if "shared_expenses" not in existing_tables:
        op.create_table(
            "shared_expenses",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("trip_id", sa.Integer(), sa.ForeignKey("trips.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("description", sa.String(length=255), nullable=False),
            sa.Column("amount", sa.Integer(), nullable=False),
            sa.Column("paid_by_user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True),
            sa.Column("split_with", sa.JSON(), nullable=False, server_default="[]"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.utc_timestamp()),
        )


def downgrade() -> None:
    op.drop_table("shared_expenses")
    op.drop_table("collaboration_comments")
    op.drop_table("trip_collaborators")
