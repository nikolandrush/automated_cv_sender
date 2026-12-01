"""add resume management and source metadata

Revision ID: 0004_resume_management
Revises: 0003_company_identity
"""
from alembic import op
import sqlalchemy as sa

revision = "0004_resume_management"
down_revision = "0003_company_identity"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "resume_profiles",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("slug", sa.String(100), nullable=False),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("target_titles", sa.JSON(), nullable=False, server_default="[]"),
        sa.Column("summary", sa.Text()),
        sa.Column("markdown_content", sa.Text(), nullable=False),
        sa.Column("status", sa.String(50), nullable=False, server_default="draft"),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(), server_default=sa.func.now()),
        sa.UniqueConstraint("slug", name="uq_resume_profile_slug"),
    )
    op.create_table(
        "role_profiles",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("canonical_title", sa.String(255), nullable=False),
        sa.Column("aliases", sa.JSON(), nullable=False, server_default="[]"),
        sa.Column("description", sa.Text()),
        sa.Column("priority", sa.Integer(), nullable=False, server_default="2"),
        sa.Column("enabled", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("associated_resume_profile_id", sa.Integer(), sa.ForeignKey("resume_profiles.id")),
        sa.UniqueConstraint("canonical_title", name="uq_role_profile_title"),
    )
    op.create_table(
        "job_sources",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column("base_url", sa.String(500)),
        sa.Column("enabled", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("priority", sa.Integer(), nullable=False, server_default="2"),
        sa.Column("collection_method", sa.String(50), nullable=False, server_default="manual"),
        sa.Column("notes", sa.Text()),
        sa.UniqueConstraint("name", name="uq_job_source_name"),
    )
    op.create_table(
        "resume_versions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("resume_profile_id", sa.Integer(), sa.ForeignKey("resume_profiles.id"), nullable=False),
        sa.Column("vacancy_id", sa.Integer(), sa.ForeignKey("vacancies.id")),
        sa.Column("version_number", sa.Integer(), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("generation_method", sa.String(50), nullable=False, server_default="manual"),
        sa.Column("status", sa.String(50), nullable=False, server_default="draft"),
        sa.Column("used_fact_ids", sa.JSON(), nullable=False, server_default="[]"),
        sa.Column("gap_analysis", sa.JSON(), nullable=False, server_default="{}"),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.now()),
    )
    op.create_index("ix_resume_versions_resume_profile_id", "resume_versions", ["resume_profile_id"])
    op.create_index("ix_resume_versions_vacancy_id", "resume_versions", ["vacancy_id"])
    op.create_table(
        "candidate_facts",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("fact", sa.Text(), nullable=False),
        sa.Column("source_document", sa.String(500), nullable=False),
        sa.Column("source_section", sa.String(255)),
        sa.Column("evidence_status", sa.String(50), nullable=False),
        sa.Column("project", sa.String(255)),
        sa.Column("confidence", sa.String(20), nullable=False, server_default="medium"),
        sa.Column("confirmed", sa.Boolean(), nullable=False, server_default=sa.false()),
    )


def downgrade() -> None:
    op.drop_table("candidate_facts")
    op.drop_index("ix_resume_versions_vacancy_id", table_name="resume_versions")
    op.drop_index("ix_resume_versions_resume_profile_id", table_name="resume_versions")
    op.drop_table("resume_versions")
    op.drop_table("job_sources")
    op.drop_table("role_profiles")
    op.drop_table("resume_profiles")
