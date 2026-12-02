"""add explicit submission confirmation fields

Revision ID: 0008_submission_confirmation
Revises: 0007_notification_dedupe_key
"""
from alembic import op
import sqlalchemy as sa

revision = "0008_submission_confirmation"
down_revision = "0007_notification_dedupe_key"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("applications", sa.Column("submission_reference", sa.String(500)))
    op.add_column("applications", sa.Column("submission_confirmed_at", sa.DateTime()))


def downgrade() -> None:
    op.drop_column("applications", "submission_confirmed_at")
    op.drop_column("applications", "submission_reference")
