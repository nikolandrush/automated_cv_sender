"""enforce normalized company identity

Revision ID: 0003_company_identity
Revises: 0002_ingestion
"""
from alembic import op

revision = "0003_company_identity"
down_revision = "0002_ingestion"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_index("uq_company_normalized_name", "companies", ["normalized_name"], unique=True)


def downgrade() -> None:
    op.drop_index("uq_company_normalized_name", table_name="companies")
