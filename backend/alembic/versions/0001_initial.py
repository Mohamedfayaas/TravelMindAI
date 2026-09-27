"""Initial migration — create all tables.

Revision ID: 0001_initial
Revises:
Create Date: 2024-01-01 00:00:00.000000

"""
from __future__ import annotations

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # ── Users ───────────────────────────────────────────────────────
    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), primary_key=True, index=True),
        sa.Column("email", sa.String(255), unique=True, index=True, nullable=False),
        sa.Column("hashed_password", sa.String(255), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )

    # ── User Preferences ────────────────────────────────────────────
    op.create_table(
        "user_preferences",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False),
        sa.Column("dietary_restrictions", sa.String(500), default="[]", nullable=False),
        sa.Column("travel_style", sa.Enum("budget", "luxury", "adventure", "relaxed", name="travel_style_enum"), nullable=True),
        sa.Column("preferred_pace", sa.Enum("relaxed", "moderate", "packed", name="preferred_pace_enum"), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )

    # ── Trips ───────────────────────────────────────────────────────
    op.create_table(
        "trips",
        sa.Column("id", sa.Integer(), primary_key=True, index=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("destination", sa.String(255), nullable=False),
        sa.Column("start_date", sa.Date(), nullable=False),
        sa.Column("end_date", sa.Date(), nullable=False),
        sa.Column("budget", sa.Integer(), nullable=False),
        sa.Column("interests", sa.JSON(), default=list, nullable=False),
        sa.Column("travelers", sa.Integer(), default=1, nullable=False),
        sa.Column("status", sa.Enum("generating", "completed", "failed", name="trip_status_enum"), default="generating", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )

    # ── Itinerary Days ──────────────────────────────────────────────
    op.create_table(
        "itinerary_days",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("trip_id", sa.Integer(), sa.ForeignKey("trips.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("day_number", sa.Integer(), nullable=False),
        sa.Column("title", sa.String(255), nullable=False),
        sa.Column("activities", sa.JSON(), default=list, nullable=False),
        sa.Column("estimated_cost", sa.Integer(), default=0, nullable=False),
        sa.Column("meal_suggestions", sa.JSON(), default=dict, nullable=False),
        sa.Column("location_lat", sa.Float(), nullable=True),
        sa.Column("location_lng", sa.Float(), nullable=True),
        sa.Column("location_name", sa.String(255), nullable=True),
    )

    # ── Refinement Logs ─────────────────────────────────────────────
    op.create_table(
        "refinement_logs",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("trip_id", sa.Integer(), sa.ForeignKey("trips.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("user_message", sa.Text(), nullable=False),
        sa.Column("ai_response_summary", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("refinement_logs")
    op.drop_table("itinerary_days")
    op.drop_table("trips")
    op.drop_table("user_preferences")
    op.drop_table("users")
