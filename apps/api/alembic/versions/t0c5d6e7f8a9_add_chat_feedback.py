"""add chat message feedback

Revision ID: t0c5d6e7f8a9
Revises: s9b4c5d6e7f8
Create Date: 2026-12-08

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "t0c5d6e7f8a9"
down_revision: str | Sequence[str] | None = "s9b4c5d6e7f8"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Store per-message thumbs feedback."""
    op.add_column(
        "chat_messages", sa.Column("feedback", sa.String(10), nullable=True)
    )


def downgrade() -> None:
    """Remove message feedback."""
    op.drop_column("chat_messages", "feedback")
