"""add workspace members

Revision ID: s9b4c5d6e7f8
Revises: r8a9b4c5d6e7
Create Date: 2026-12-07

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "s9b4c5d6e7f8"
down_revision: str | Sequence[str] | None = "r8a9b4c5d6e7"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Create workspace membership and backfill existing access."""
    op.create_table(
        "workspace_members",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column(
            "workspace_id",
            sa.Uuid(),
            sa.ForeignKey("workspaces.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "user_id",
            sa.Uuid(),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "created_at", sa.DateTime(), nullable=False, server_default=sa.func.now()
        ),
        sa.UniqueConstraint(
            "workspace_id", "user_id", name="uq_workspace_members_pair"
        ),
    )
    op.create_index(
        op.f("ix_workspace_members_workspace_id"),
        "workspace_members",
        ["workspace_id"],
    )
    op.create_index(
        op.f("ix_workspace_members_user_id"), "workspace_members", ["user_id"]
    )

    # Preserve the previous behaviour: every existing non-admin user keeps
    # access to every existing workspace until an admin curates memberships.
    op.execute(
        sa.text(
            "INSERT INTO workspace_members (id, workspace_id, user_id) "
            "SELECT gen_random_uuid(), w.id, u.id "
            "FROM workspaces w CROSS JOIN users u "
            "WHERE u.role <> 'admin' "
            "ON CONFLICT (workspace_id, user_id) DO NOTHING"
        )
    )


def downgrade() -> None:
    """Remove workspace membership."""
    op.drop_index(
        op.f("ix_workspace_members_user_id"), table_name="workspace_members"
    )
    op.drop_index(
        op.f("ix_workspace_members_workspace_id"), table_name="workspace_members"
    )
    op.drop_table("workspace_members")
