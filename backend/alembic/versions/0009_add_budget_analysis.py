"""add budget_analyses table

Revision ID: 0009_add_budget_analysis
Revises: 0008_add_error_log_context
Create Date: 2026-08-05 00:00:00.000000
"""
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = '0009_add_budget_analysis'
down_revision = '0008_add_error_log_context'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        'budget_analyses',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('trip_id', sa.Integer(), sa.ForeignKey('trips.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('user_id', sa.Integer(), sa.ForeignKey('users.id', ondelete='SET NULL'), nullable=True, index=True),
        sa.Column('raw_result', sa.JSON(), nullable=False),
        sa.Column('normalized_result', sa.JSON(), nullable=True),
        sa.Column('summary', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    )


def downgrade():
    op.drop_table('budget_analyses')
