"""add semantic matching cache and ranking

Revision ID: 0010_semantic_matching
Revises: 0009_search_profiles
"""
from alembic import op
import sqlalchemy as sa


revision = "0010_semantic_matching"
down_revision = "0009_search_profiles"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "embedding_cache",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("chunk_type", sa.String(100), nullable=False),
        sa.Column("source", sa.String(500), nullable=False),
        sa.Column("entity_id", sa.String(255)),
        sa.Column("text_hash", sa.String(64), nullable=False),
        sa.Column("model_name", sa.String(255), nullable=False),
        sa.Column("model_version", sa.String(100), nullable=False),
        sa.Column("dimension", sa.Integer(), nullable=False),
        sa.Column("embedding", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.now()),
        sa.UniqueConstraint("chunk_type", "source", "entity_id", "text_hash", "model_name", "model_version", name="uq_embedding_cache_identity"),
    )
    op.create_index("ix_embedding_cache_chunk_type", "embedding_cache", ["chunk_type"])
    op.create_index("ix_embedding_cache_text_hash", "embedding_cache", ["text_hash"])
    op.create_table(
        "semantic_matches",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("vacancy_id", sa.Integer(), sa.ForeignKey("vacancies.id"), nullable=False),
        sa.Column("resume_profile_id", sa.Integer(), sa.ForeignKey("resume_profiles.id"), nullable=False),
        sa.Column("model_name", sa.String(255), nullable=False),
        sa.Column("model_version", sa.String(100), nullable=False),
        sa.Column("dimension", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(50), nullable=False),
        sa.Column("score", sa.Float(), nullable=False),
        sa.Column("components", sa.JSON(), nullable=False),
        sa.Column("explanation", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.now()),
        sa.UniqueConstraint("vacancy_id", "resume_profile_id", "model_name", "model_version", name="uq_semantic_match_run"),
    )
    op.create_index("ix_semantic_matches_vacancy_id", "semantic_matches", ["vacancy_id"])
    op.create_index("ix_semantic_matches_resume_profile_id", "semantic_matches", ["resume_profile_id"])


def downgrade() -> None:
    op.drop_table("semantic_matches")
    op.drop_index("ix_embedding_cache_text_hash", table_name="embedding_cache")
    op.drop_index("ix_embedding_cache_chunk_type", table_name="embedding_cache")
    op.drop_table("embedding_cache")
