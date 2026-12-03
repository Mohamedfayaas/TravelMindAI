"""Add experience, accessibility, transport and sustainability preferences."""
from alembic import op
import sqlalchemy as sa


revision = "0016_add_richer_travel_preferences"
down_revision = "0015_add_email_verification"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "user_preferences",
        sa.Column("experience_preferences", sa.String(length=1000), server_default="[]", nullable=False),
    )
    op.add_column(
        "user_preferences",
        sa.Column("accessibility_needs", sa.String(length=1000), server_default="[]", nullable=False),
    )
    op.add_column(
        "user_preferences",
        sa.Column("preferred_transport", sa.String(length=32), server_default="public_transit", nullable=False),
    )
    op.add_column(
        "user_preferences",
        sa.Column("sustainability_priority", sa.Boolean(), server_default=sa.false(), nullable=False),
    )


def downgrade() -> None:
    op.drop_column("user_preferences", "sustainability_priority")
    op.drop_column("user_preferences", "preferred_transport")
    op.drop_column("user_preferences", "accessibility_needs")
    op.drop_column("user_preferences", "experience_preferences")
