"""Add day feedback table for thumbs up/down ratings.

Revision ID: 0005_add_feedback
Revises: 0004_add_packing
Create Date: 2024-07-23 10:00:00.000000

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0005_add_feedback"
down_revision: Union[str, None] = "0004_add_packing"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Create day_feedbacks table
    op.create_table(
        "day_feedbacks",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("itinerary_day_id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("rating", sa.String(20), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(),
            nullable=False,
            server_default=sa.func.utc_timestamp(),
        ),
        sa.ForeignKeyConstraint(
            ["itinerary_day_id"],
            ["itinerary_days.id"],
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
    )

    # Create indexes for faster lookups
    op.create_index(
        "ix_day_feedbacks_user_id",
        "day_feedbacks",
        ["user_id"],
        unique=False,
    )
    op.create_index(
        "ix_day_feedbacks_itinerary_day_id",
        "day_feedbacks",
        ["itinerary_day_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_day_feedbacks_itinerary_day_id", table_name="day_feedbacks")
    op.drop_index("ix_day_feedbacks_user_id", table_name="day_feedbacks")
    op.drop_table("day_feedbacks")
