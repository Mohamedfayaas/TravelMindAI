"""Add user-reported booking statuses for trips.

Revision ID: 0012_add_trip_booking_statuses
Revises: 0011_add_admin_analytics
Create Date: 2026-12-01 09:50:00
"""
from alembic import op
import sqlalchemy as sa


revision = "0012_add_trip_booking_statuses"
down_revision = "0011_add_admin_analytics"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "trip_booking_statuses",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("trip_id", sa.Integer(), nullable=False),
        sa.Column("provider", sa.String(length=32), nullable=False),
        sa.Column("status", sa.String(length=16), nullable=False),
        sa.Column("note", sa.String(length=500), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["trip_id"], ["trips.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("trip_id", "provider", name="uq_trip_booking_status_provider"),
    )
    op.create_index(
        op.f("ix_trip_booking_statuses_trip_id"),
        "trip_booking_statuses",
        ["trip_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_trip_booking_statuses_trip_id"), table_name="trip_booking_statuses")
    op.drop_table("trip_booking_statuses")
