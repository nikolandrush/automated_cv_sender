"""store prepared application cover letters

Revision ID: 0011_application_cover_letter
Revises: 0010_semantic_matching
"""

from alembic import op
import sqlalchemy as sa

revision = "0011_application_cover_letter"
down_revision = "0010_semantic_matching"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("applications", sa.Column("cover_letter", sa.Text(), nullable=True))


def downgrade() -> None:
    op.drop_column("applications", "cover_letter")
