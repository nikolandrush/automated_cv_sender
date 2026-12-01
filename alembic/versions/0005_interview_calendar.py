"""add interview scheduling foundation

Revision ID: 0005_interview_calendar
Revises: 0004_resume_management
"""
from alembic import op
import sqlalchemy as sa

revision = "0005_interview_calendar"
down_revision = "0004_resume_management"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "interviews",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("application_id", sa.Integer(), sa.ForeignKey("applications.id"), nullable=False),
        sa.Column("resume_profile_id", sa.Integer(), sa.ForeignKey("resume_profiles.id")),
        sa.Column("external_event_id", sa.String(255), unique=True),
        sa.Column("title", sa.String(500), nullable=False),
        sa.Column("topic", sa.String(255), nullable=False),
        sa.Column("starts_at", sa.DateTime(), nullable=False),
        sa.Column("ends_at", sa.DateTime(), nullable=False),
        sa.Column("status", sa.String(50), nullable=False, server_default="planned"),
        sa.Column("preparation_hours", sa.Integer(), nullable=False, server_default="10"),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.now()),
    )
    op.create_index("ix_interviews_application_id", "interviews", ["application_id"])
    op.create_index("ix_interviews_resume_profile_id", "interviews", ["resume_profile_id"])


def downgrade() -> None:
    op.drop_index("ix_interviews_resume_profile_id", table_name="interviews")
    op.drop_index("ix_interviews_application_id", table_name="interviews")
    op.drop_table("interviews")
