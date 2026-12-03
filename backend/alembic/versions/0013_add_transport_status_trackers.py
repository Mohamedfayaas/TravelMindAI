"""Add per-trip live flight and train status trackers.

Revision ID: 0013_add_transport_status_trackers
Revises: 0012_add_trip_booking_statuses
Create Date: 2026-12-01 08:00:00.000000
"""
from alembic import op
import sqlalchemy as sa


revision = "0013_add_transport_status_trackers"
down_revision = "0012_add_trip_booking_statuses"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "transport_status_trackers",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("trip_id", sa.Integer(), nullable=False),
        sa.Column("mode", sa.String(length=10), nullable=False),
        sa.Column("identifier", sa.String(length=20), nullable=False),
        sa.Column("travel_date", sa.Date(), nullable=False),
        sa.Column("alert_enabled", sa.Boolean(), nullable=False),
        sa.Column("status", sa.String(length=80), nullable=True),
        sa.Column("delay_minutes", sa.Integer(), nullable=True),
        sa.Column("current_location", sa.String(length=255), nullable=True),
        sa.Column("origin", sa.String(length=255), nullable=True),
        sa.Column("destination", sa.String(length=255), nullable=True),
        sa.Column("scheduled_departure", sa.String(length=80), nullable=True),
        sa.Column("estimated_departure", sa.String(length=80), nullable=True),
        sa.Column("scheduled_arrival", sa.String(length=80), nullable=True),
        sa.Column("estimated_arrival", sa.String(length=80), nullable=True),
        sa.Column("provider_name", sa.String(length=80), nullable=True),
        sa.Column("last_checked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_alert_key", sa.String(length=100), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["trip_id"], ["trips.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "trip_id",
            "mode",
            "identifier",
            "travel_date",
            name="uq_transport_tracker_trip_mode_identifier_date",
        ),
    )
    op.create_index(
        op.f("ix_transport_status_trackers_trip_id"),
        "transport_status_trackers",
        ["trip_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(
        op.f("ix_transport_status_trackers_trip_id"),
        table_name="transport_status_trackers",
    )
    op.drop_table("transport_status_trackers")
