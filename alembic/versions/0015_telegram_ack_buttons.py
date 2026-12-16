"""add telegram_message_id to notifications and a telegram bot update-offset table

Revision ID: 0015_telegram_ack_buttons
Revises: 0014_workatastartup_chat_monitor
"""

from alembic import op
import sqlalchemy as sa

revision = "0015_telegram_ack_buttons"
down_revision = "0014_workatastartup_chat_monitor"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("notifications", sa.Column("telegram_message_id", sa.Integer()))
    op.create_table(
        "telegram_bot_state",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("last_update_id", sa.Integer()),
    )


def downgrade() -> None:
    op.drop_table("telegram_bot_state")
    op.drop_column("notifications", "telegram_message_id")
