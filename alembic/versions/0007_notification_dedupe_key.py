"""make notification creation idempotent

Revision ID: 0007_notification_dedupe_key
Revises: 0006_autonomous_agent_state
"""
from alembic import op
import sqlalchemy as sa

revision = "0007_notification_dedupe_key"
down_revision = "0006_autonomous_agent_state"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("notifications", sa.Column("dedupe_key", sa.String(500), nullable=True))
    op.execute("UPDATE notifications SET dedupe_key = kind || ':' || id::text WHERE dedupe_key IS NULL")
    op.alter_column("notifications", "dedupe_key", nullable=False)
    op.create_unique_constraint("uq_notifications_dedupe_key", "notifications", ["dedupe_key"])


def downgrade() -> None:
    op.drop_constraint("uq_notifications_dedupe_key", "notifications", type_="unique")
    op.drop_column("notifications", "dedupe_key")
