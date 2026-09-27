"""Add request_path and user_id to error_logs

Revision ID: 0008_add_error_log_context
Revises: 0007_add_error_logs
Create Date: 2026-08-05 00:00:00.000000
"""
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = '0008_add_error_log_context'
down_revision = '0007_add_error_logs'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column('error_logs', sa.Column('request_path', sa.String(length=1024), nullable=True))
    op.add_column('error_logs', sa.Column('user_id', sa.Integer(), nullable=True))


def downgrade() -> None:
    op.drop_column('error_logs', 'user_id')
    op.drop_column('error_logs', 'request_path')
