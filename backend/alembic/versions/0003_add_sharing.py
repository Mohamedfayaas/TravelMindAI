"""add shared_trips table

Revision ID: 0003_add_sharing
Revises: 0002_add_admin_and_tracking
Create Date: 2026-07-23 00:00:00.000000
"""
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = '0003_add_sharing'
down_revision = '0002_add_admin_and_tracking'
branch_labels = None
depends_on = None


def upgrade():
    # Create shared_trips table
    op.create_table(
        'shared_trips',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('trip_id', sa.Integer(), sa.ForeignKey('trips.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('share_token', sa.String(length=64), nullable=False, unique=True, index=True),
        sa.Column('is_public', sa.Boolean(), nullable=False, server_default=sa.text('1')),
        sa.Column('view_count', sa.Integer(), nullable=False, server_default=sa.text('0')),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    )


def downgrade():
    op.drop_table('shared_trips')
