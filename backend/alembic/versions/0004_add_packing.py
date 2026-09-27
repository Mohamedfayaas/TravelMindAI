"""add packing_items table

Revision ID: 0004_add_packing
Revises: 0003_add_sharing
Create Date: 2026-07-23 00:00:00.000000
"""
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = '0004_add_packing'
down_revision = '0003_add_sharing'
branch_labels = None
depends_on = None


def upgrade():
    # Create packing_items table
    op.create_table(
        'packing_items',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('trip_id', sa.Integer(), sa.ForeignKey('trips.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('item_name', sa.String(length=255), nullable=False),
        sa.Column('category', sa.String(length=50), nullable=False, server_default='other'),
        sa.Column('is_checked', sa.Boolean(), nullable=False, server_default=sa.text('0')),
        sa.Column('is_ai_suggested', sa.Boolean(), nullable=False, server_default=sa.text('0')),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    )


def downgrade():
    op.drop_table('packing_items')
