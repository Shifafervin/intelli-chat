"""add hnsw vector index

Revision ID: 62a5fa477a86
Revises: 1a7fbf57cefd
Create Date: 2026-12-29 14:50:57.198326

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '62a5fa477a86'
down_revision: Union[str, Sequence[str], None] = '1a7fbf57cefd'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("""
        CREATE INDEX IF NOT EXISTS ix_document_chunks_embedding_hnsw
        ON document_chunks
        USING hnsw (embedding vector_cosine_ops);
    """)


def downgrade() -> None:
    op.execute("""
        DROP INDEX IF EXISTS ix_document_chunks_embedding_hnsw;
    """)