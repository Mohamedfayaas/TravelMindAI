"""add activity_suggestions and activity_votes tables for collaborative planning

Revision ID: 0010_add_activity_suggestions
Revises: 0009_add_budget_analysis
Create Date: 2026-08-31 00:00:00.000000
"""
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = '0010_add_activity_suggestions'
down_revision = '0009_add_budget_analysis'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        'activity_suggestions',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('trip_id', sa.Integer(), sa.ForeignKey('trips.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('itinerary_day_id', sa.Integer(), sa.ForeignKey('itinerary_days.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('suggested_by_user_id', sa.Integer(), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('activity_title', sa.String(255), nullable=False),
        sa.Column('description', sa.Text(), nullable=False),
        sa.Column('estimated_cost', sa.Integer(), default=0, nullable=False),
        sa.Column('activity_type', sa.String(50), nullable=False),
        sa.Column('reason_for_suggestion', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    )
    
    op.create_table(
        'activity_votes',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('suggestion_id', sa.Integer(), sa.ForeignKey('activity_suggestions.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('user_id', sa.Integer(), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('vote_value', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    )


def downgrade():
    op.drop_table('activity_votes')
    op.drop_table('activity_suggestions')
