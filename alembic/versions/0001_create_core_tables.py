"""create core job search tables

Revision ID: 0001_core
Revises:
"""
from alembic import op
import sqlalchemy as sa

revision = "0001_core"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "companies",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("normalized_name", sa.String(255), nullable=False),
        sa.Column("aliases", sa.Text()),
        sa.Column("website", sa.String(500)),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(), server_default=sa.func.now()),
    )
    op.create_index("ix_companies_normalized_name", "companies", ["normalized_name"])
    op.create_table(
        "vacancies",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("company_id", sa.Integer(), sa.ForeignKey("companies.id"), nullable=False),
        sa.Column("role_title", sa.String(255), nullable=False),
        sa.Column("normalized_role_title", sa.String(255), nullable=False),
        sa.Column("description", sa.Text()),
        sa.Column("location", sa.String(255)),
        sa.Column("work_format", sa.String(50)),
        sa.Column("status", sa.String(50), nullable=False, server_default="open"),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(), server_default=sa.func.now()),
        sa.UniqueConstraint("company_id", "normalized_role_title", name="uq_vacancy_identity"),
    )
    op.create_index("ix_vacancies_company_id", "vacancies", ["company_id"])
    op.create_index("ix_vacancies_normalized_role_title", "vacancies", ["normalized_role_title"])
    op.create_table(
        "vacancy_postings",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("vacancy_id", sa.Integer(), sa.ForeignKey("vacancies.id"), nullable=False),
        sa.Column("platform", sa.String(100), nullable=False),
        sa.Column("external_job_id", sa.String(255)),
        sa.Column("posting_url", sa.String(1000), nullable=False),
        sa.Column("application_url", sa.String(1000)),
        sa.Column("raw_title", sa.String(500)),
        sa.Column("first_seen_at", sa.DateTime(), server_default=sa.func.now()),
        sa.Column("last_seen_at", sa.DateTime(), server_default=sa.func.now()),
        sa.UniqueConstraint("platform", "external_job_id", name="uq_posting_external"),
    )
    op.create_index("ix_vacancy_postings_vacancy_id", "vacancy_postings", ["vacancy_id"])
    op.create_table(
        "applications",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("vacancy_id", sa.Integer(), sa.ForeignKey("vacancies.id"), nullable=False),
        sa.Column("posting_id", sa.Integer(), sa.ForeignKey("vacancy_postings.id")),
        sa.Column("submission_platform", sa.String(100)),
        sa.Column("submission_url", sa.String(1000)),
        sa.Column("status", sa.String(50), nullable=False, server_default="draft"),
        sa.Column("submitted_at", sa.DateTime()),
        sa.Column("notes", sa.Text()),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(), server_default=sa.func.now()),
    )
    op.create_index("ix_applications_vacancy_id", "applications", ["vacancy_id"])
    op.create_table(
        "application_status_history",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("application_id", sa.Integer(), sa.ForeignKey("applications.id"), nullable=False),
        sa.Column("from_status", sa.String(50)),
        sa.Column("to_status", sa.String(50), nullable=False),
        sa.Column("changed_at", sa.DateTime(), server_default=sa.func.now()),
        sa.Column("note", sa.Text()),
    )
    op.create_index("ix_application_status_history_application_id", "application_status_history", ["application_id"])


def downgrade() -> None:
    op.drop_table("application_status_history")
    op.drop_table("applications")
    op.drop_table("vacancy_postings")
    op.drop_table("vacancies")
    op.drop_index("ix_companies_normalized_name", table_name="companies")
    op.drop_table("companies")
