"""add resume_version_id to applications, backfilled from existing notes

Revision ID: 0016_application_resume_version
Revises: 0015_telegram_ack_buttons
"""

from alembic import op
import sqlalchemy as sa

revision = "0016_application_resume_version"
down_revision = "0015_telegram_ack_buttons"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("applications", sa.Column("resume_version_id", sa.Integer(), sa.ForeignKey("resume_versions.id")))
    # Older applications recorded the generated resume only as free text inside
    # notes ("resume_version_id=123"); recover the real column from it so the
    # dashboard can show which resume was prepared without parsing notes.
    op.execute(
        """
        UPDATE applications
        SET resume_version_id = (substring(notes from 'resume_version_id=([0-9]+)'))::integer
        WHERE notes ~ 'resume_version_id=[0-9]+'
          AND (substring(notes from 'resume_version_id=([0-9]+)'))::integer IN (SELECT id FROM resume_versions)
        """
    )


def downgrade() -> None:
    op.drop_column("applications", "resume_version_id")
