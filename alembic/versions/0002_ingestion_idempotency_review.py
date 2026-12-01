"""add posting identity and fuzzy review fields

Revision ID: 0002_ingestion
Revises: 0001_core
"""
from alembic import op
import sqlalchemy as sa

revision = "0002_ingestion"
down_revision = "0001_core"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("vacancy_postings") as batch:
        batch.alter_column("vacancy_id", nullable=True)
        batch.alter_column("posting_url", nullable=True)
        batch.add_column(sa.Column("source_company_name", sa.String(255)))
        batch.add_column(sa.Column("source_role_title", sa.String(255)))
        batch.add_column(sa.Column("normalized_posting_url", sa.String(1000)))
        batch.add_column(sa.Column("suggested_vacancy_id", sa.Integer(), sa.ForeignKey("vacancies.id", name="fk_posting_suggested_vacancy")))
        batch.add_column(sa.Column("status", sa.String(50), nullable=False, server_default="confirmed"))
        batch.add_column(sa.Column("similarity_score", sa.Float()))
    op.create_index("ix_vacancy_postings_normalized_posting_url", "vacancy_postings", ["normalized_posting_url"])
    op.create_index("ix_vacancy_postings_suggested_vacancy_id", "vacancy_postings", ["suggested_vacancy_id"])
    op.create_index("uq_posting_url", "vacancy_postings", ["platform", "normalized_posting_url"], unique=True)


def downgrade() -> None:
    op.drop_index("ix_vacancy_postings_suggested_vacancy_id", table_name="vacancy_postings")
    op.drop_index("ix_vacancy_postings_normalized_posting_url", table_name="vacancy_postings")
    op.drop_index("uq_posting_url", table_name="vacancy_postings")
    with op.batch_alter_table("vacancy_postings") as batch:
        batch.drop_column("similarity_score")
        batch.drop_column("status")
        batch.drop_column("suggested_vacancy_id")
        batch.drop_column("normalized_posting_url")
        batch.drop_column("source_role_title")
        batch.drop_column("source_company_name")
        batch.alter_column("posting_url", nullable=False)
        batch.alter_column("vacancy_id", nullable=False)
