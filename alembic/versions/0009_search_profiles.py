"""add configurable search profiles

Revision ID: 0009_search_profiles
Revises: 0008_submission_confirmation
"""
from alembic import op
import sqlalchemy as sa


revision = "0009_search_profiles"
down_revision = "0008_submission_confirmation"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "search_profiles",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("include_keywords", sa.JSON(), nullable=False),
        sa.Column("exclude_keywords", sa.JSON(), nullable=False),
        sa.Column("location_keywords", sa.JSON(), nullable=False),
        sa.Column("work_formats", sa.JSON(), nullable=False),
        sa.Column("min_score", sa.Integer(), nullable=False),
        sa.Column("enabled", sa.Boolean(), nullable=False),
        sa.Column("resume_profile_id", sa.Integer(), sa.ForeignKey("resume_profiles.id")),
        sa.UniqueConstraint("name", name="uq_search_profile_name"),
    )


def downgrade() -> None:
    op.drop_table("search_profiles")
