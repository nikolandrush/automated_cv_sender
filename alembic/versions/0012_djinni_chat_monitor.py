"""add Djinni chat thread and message monitoring tables

Revision ID: 0012_djinni_chat_monitor
Revises: 0011_application_cover_letter
"""

from alembic import op
import sqlalchemy as sa

revision = "0012_djinni_chat_monitor"
down_revision = "0011_application_cover_letter"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "djinni_chat_monitor_state",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("initialized_at", sa.DateTime()),
        sa.Column("last_full_sync_at", sa.DateTime()),
    )
    op.create_table(
        "djinni_chat_threads",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("thread_id", sa.String(100), nullable=False),
        sa.Column("url", sa.String(1000)),
        sa.Column("company", sa.String(255)),
        sa.Column("recruiter", sa.String(255)),
        sa.Column("vacancy_title", sa.String(500)),
        sa.Column("last_preview", sa.Text()),
        sa.Column("last_preview_is_own", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("first_seen_at", sa.DateTime(), server_default=sa.func.now()),
        sa.Column("last_checked_at", sa.DateTime()),
        sa.Column("last_incoming_at", sa.DateTime()),
        sa.UniqueConstraint("thread_id", name="uq_djinni_chat_thread_id"),
    )
    op.create_table(
        "djinni_chat_messages",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("thread_id", sa.String(100), nullable=False),
        sa.Column("external_id", sa.String(100), nullable=False),
        sa.Column("direction", sa.String(20), nullable=False),
        sa.Column("sender", sa.String(255)),
        sa.Column("body", sa.Text(), nullable=False, server_default=""),
        sa.Column("sent_at_raw", sa.String(100)),
        sa.Column("sent_at", sa.DateTime()),
        sa.Column("alert_required", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.now()),
        sa.Column("notified_at", sa.DateTime()),
        sa.UniqueConstraint("external_id", name="uq_djinni_chat_message_external_id"),
    )
    op.create_index("ix_djinni_chat_messages_thread_id", "djinni_chat_messages", ["thread_id"])


def downgrade() -> None:
    op.drop_index("ix_djinni_chat_messages_thread_id", table_name="djinni_chat_messages")
    op.drop_table("djinni_chat_messages")
    op.drop_table("djinni_chat_threads")
    op.drop_table("djinni_chat_monitor_state")
