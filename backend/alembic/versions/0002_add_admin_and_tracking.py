"""add admin role, prompt_versions and trip_generations

Revision ID: 0002_add_admin_and_tracking
Revises: 0001_initial
Create Date: 2026-07-23 00:00:00.000000
"""
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = '0002_add_admin_and_tracking'
down_revision = '0001_initial'
branch_labels = None
depends_on = None


def upgrade():
    # Add role column to users
    op.add_column('users', sa.Column('role', sa.String(length=50), nullable=False, server_default='user'))
    # Create prompt_versions
    op.create_table(
        'prompt_versions',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('version_label', sa.String(length=100), nullable=False),
        sa.Column('system_prompt_text', sa.Text(), nullable=False),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default=sa.text('0')),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    )
    # Create trip_generations
    op.create_table(
        'trip_generations',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('trip_id', sa.Integer(), sa.ForeignKey('trips.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('prompt_version_id', sa.Integer(), sa.ForeignKey('prompt_versions.id', ondelete='SET NULL'), nullable=True),
        sa.Column('model_used', sa.String(length=100), nullable=True),
        sa.Column('tokens_used', sa.Integer(), nullable=True),
        sa.Column('cost_usd', sa.Float(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    )


def downgrade():
    op.drop_table('trip_generations')
    op.drop_table('prompt_versions')
    op.drop_column('users', 'role')
