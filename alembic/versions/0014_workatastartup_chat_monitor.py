"""add Work at a Startup chat thread and message monitoring tables

Revision ID: 0014_workatastartup_chat_monitor
Revises: 0013_djinni_chat_baseline_flag
"""

from alembic import op
import sqlalchemy as sa

revision = "0014_workatastartup_chat_monitor"
down_revision = "0013_djinni_chat_baseline_flag"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "workatastartup_chat_monitor_state",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("initialized_at", sa.DateTime()),
        sa.Column("last_full_sync_at", sa.DateTime()),
    )
    op.create_table(
        "workatastartup_chat_threads",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("thread_id", sa.String(100), nullable=False),
        sa.Column("url", sa.String(1000)),
        sa.Column("company", sa.String(255)),
        sa.Column("last_preview", sa.Text()),
        sa.Column("first_seen_at", sa.DateTime(), server_default=sa.func.now()),
        sa.Column("last_checked_at", sa.DateTime()),
        sa.Column("last_incoming_at", sa.DateTime()),
        sa.UniqueConstraint("thread_id", name="uq_workatastartup_chat_thread_id"),
    )
    op.create_table(
        "workatastartup_chat_messages",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("thread_id", sa.String(100), nullable=False),
        sa.Column("external_id", sa.String(300), nullable=False),
        sa.Column("direction", sa.String(20), nullable=False),
        sa.Column("sender", sa.String(255)),
        sa.Column("body", sa.Text(), nullable=False, server_default=""),
        sa.Column("sent_at_raw", sa.String(100)),
        sa.Column("alert_required", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("baseline", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.now()),
        sa.Column("notified_at", sa.DateTime()),
        sa.UniqueConstraint("external_id", name="uq_workatastartup_chat_message_external_id"),
    )
    op.create_index("ix_workatastartup_chat_messages_thread_id", "workatastartup_chat_messages", ["thread_id"])


def downgrade() -> None:
    op.drop_index("ix_workatastartup_chat_messages_thread_id", table_name="workatastartup_chat_messages")
    op.drop_table("workatastartup_chat_messages")
    op.drop_table("workatastartup_chat_threads")
    op.drop_table("workatastartup_chat_monitor_state")
