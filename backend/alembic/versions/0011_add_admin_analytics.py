"""Add admin analytics tables.

Revision ID: 0011_add_admin_analytics
Revises: 0010_add_activity_suggestions
Create Date: 2024-01-01 00:00:00.000000

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '0011_add_admin_analytics'
down_revision = '0010_add_activity_suggestions'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Create admin_analytics table
    op.create_table(
        'admin_analytics',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('admin_id', sa.Integer(), nullable=False),
        sa.Column('action_type', sa.String(50), nullable=False),
        sa.Column('action_description', sa.Text(), nullable=True),
        sa.Column('timestamp', sa.DateTime(timezone=True), nullable=False),
        sa.Column('resource_type', sa.String(50), nullable=True),
        sa.Column('resource_id', sa.Integer(), nullable=True),
        sa.Column('details_json', sa.Text(), nullable=True),
        sa.ForeignKeyConstraint(['admin_id'], ['users.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_admin_analytics_admin_id'), 'admin_analytics', ['admin_id'], unique=False)
    op.create_index(op.f('ix_admin_analytics_timestamp'), 'admin_analytics', ['timestamp'], unique=False)

    # Create trip_usage_metrics table
    op.create_table(
        'trip_usage_metrics',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('trip_id', sa.Integer(), nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('itinerary_updates', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('refinement_count', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('collaborator_count', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('shared_count', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('activity_suggestions_count', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('voting_participation', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('budget_optimizations', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('ai_requests_count', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('ai_cost_usd', sa.Float(), nullable=False, server_default='0.0'),
        sa.Column('days_since_creation', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('engagement_score', sa.Float(), nullable=False, server_default='0.0'),
        sa.Column('last_updated', sa.DateTime(timezone=True), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(['trip_id'], ['trips.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_trip_usage_metrics_trip_id'), 'trip_usage_metrics', ['trip_id'], unique=False)
    op.create_index(op.f('ix_trip_usage_metrics_user_id'), 'trip_usage_metrics', ['user_id'], unique=False)
    op.create_index(op.f('ix_trip_usage_metrics_created_at'), 'trip_usage_metrics', ['created_at'], unique=False)

    # Create user_activity table
    op.create_table(
        'user_activity',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('total_trips_created', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('total_trips_shared', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('total_collaborations', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('total_ai_requests', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('total_ai_cost_usd', sa.Float(), nullable=False, server_default='0.0'),
        sa.Column('last_login', sa.DateTime(timezone=True), nullable=True),
        sa.Column('last_trip_created', sa.DateTime(timezone=True), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('is_premium', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('days_since_signup', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('days_since_last_activity', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('user_quality_score', sa.Float(), nullable=False, server_default='0.0'),
        sa.Column('last_updated', sa.DateTime(timezone=True), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_user_activity_user_id'), 'user_activity', ['user_id'], unique=False)
    op.create_index(op.f('ix_user_activity_created_at'), 'user_activity', ['created_at'], unique=False)


def downgrade() -> None:
    # Drop tables in reverse order
    op.drop_index(op.f('ix_user_activity_created_at'), table_name='user_activity')
    op.drop_index(op.f('ix_user_activity_user_id'), table_name='user_activity')
    op.drop_table('user_activity')
    
    op.drop_index(op.f('ix_trip_usage_metrics_created_at'), table_name='trip_usage_metrics')
    op.drop_index(op.f('ix_trip_usage_metrics_user_id'), table_name='trip_usage_metrics')
    op.drop_index(op.f('ix_trip_usage_metrics_trip_id'), table_name='trip_usage_metrics')
    op.drop_table('trip_usage_metrics')
    
    op.drop_index(op.f('ix_admin_analytics_timestamp'), table_name='admin_analytics')
    op.drop_index(op.f('ix_admin_analytics_admin_id'), table_name='admin_analytics')
    op.drop_table('admin_analytics')
