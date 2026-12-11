"""mark Djinni chat baseline history so hourly reports count only new messages

Revision ID: 0013_djinni_chat_baseline_flag
Revises: 0012_djinni_chat_monitor
"""

from alembic import op
import sqlalchemy as sa

revision = "0013_djinni_chat_baseline_flag"
down_revision = "0012_djinni_chat_monitor"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "djinni_chat_messages",
        sa.Column("baseline", sa.Boolean(), nullable=False, server_default=sa.false()),
    )
    # Every row that existed before this migration came from the one-time
    # silent baseline, so exclude it from hourly "new messages" statistics.
    op.execute("UPDATE djinni_chat_messages SET baseline = true")


def downgrade() -> None:
    op.drop_column("djinni_chat_messages", "baseline")
