"""
AI Workspace API — Workspace Service

Handles creation and management of workspaces and their memberships.
"""

import uuid
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.errors import WorkspaceValidationError
from app.models.database import User, Workspace, WorkspaceMember
from app.models.enums import Role
from app.models.workspace import WorkspaceCreate
from app.services.storage import UPLOADS_ROOT


class WorkspaceService:
    @staticmethod
    async def create_workspace(
        data: WorkspaceCreate, user: User, db: AsyncSession
    ) -> Workspace:
        """Create a workspace and grant the creator access."""
        db_workspace = Workspace(name=data.name, description=data.description)
        db.add(db_workspace)
        await db.flush()
        db.add(WorkspaceMember(workspace_id=db_workspace.id, user_id=user.id))
        await db.commit()
        await db.refresh(db_workspace)
        WorkspaceService._write_runtime_readme(db_workspace)
        return db_workspace

    @staticmethod
    def _write_runtime_readme(workspace: Workspace) -> None:
        """Stamp the workspace directory so runtime services can identify it.

        The runtime IDE and terminal browse the uploads volume; the README makes
        the workspace human-identifiable there. Failures never block creation.
        """
        try:
            workspace_dir = Path(UPLOADS_ROOT) / str(workspace.id)
            workspace_dir.mkdir(parents=True, exist_ok=True)
            description = workspace.description or ""
            body = f"# {workspace.name}\n\n{description}\n"
            (workspace_dir / "README.md").write_text(body, encoding="utf-8")
        except OSError:
            pass

    @staticmethod
    async def list_workspaces(user: User, db: AsyncSession) -> list[Workspace]:
        """List workspaces the user can access; admins see everything."""
        statement = (
            select(Workspace)
            .options(selectinload(Workspace.documents))
            .order_by(Workspace.created_at.desc())
        )
        if user.role != Role.ADMIN:
            statement = statement.join(
                WorkspaceMember,
                WorkspaceMember.workspace_id == Workspace.id,
            ).where(WorkspaceMember.user_id == user.id)
        result = await db.execute(statement)
        return list(result.scalars().all())

    @staticmethod
    async def get_workspace(
        workspace_id: uuid.UUID, db: AsyncSession
    ) -> Workspace | None:
        """Get a specific workspace by ID."""
        result = await db.execute(
            select(Workspace)
            .options(selectinload(Workspace.documents))
            .where(Workspace.id == workspace_id)
        )
        return result.scalar_one_or_none()

    @staticmethod
    async def list_members(
        workspace_id: uuid.UUID, db: AsyncSession
    ) -> list[tuple[User, WorkspaceMember]]:
        result = await db.execute(
            select(User, WorkspaceMember)
            .join(WorkspaceMember, WorkspaceMember.user_id == User.id)
            .where(WorkspaceMember.workspace_id == workspace_id)
            .order_by(User.email)
        )
        return [(user, member) for user, member in result.all()]

    @staticmethod
    async def add_member(
        workspace_id: uuid.UUID, email: str, db: AsyncSession
    ) -> tuple[User, WorkspaceMember]:
        user = await db.scalar(select(User).where(User.email == email.strip().lower()))
        if user is None:
            raise WorkspaceValidationError("No user with that email")
        existing = await db.scalar(
            select(WorkspaceMember.id).where(
                WorkspaceMember.workspace_id == workspace_id,
                WorkspaceMember.user_id == user.id,
            )
        )
        if existing is not None:
            raise WorkspaceValidationError("User is already a member")
        member = WorkspaceMember(workspace_id=workspace_id, user_id=user.id)
        db.add(member)
        await db.commit()
        await db.refresh(member)
        return user, member

    @staticmethod
    async def remove_member(
        workspace_id: uuid.UUID, user_id: uuid.UUID, db: AsyncSession
    ) -> None:
        member = await db.scalar(
            select(WorkspaceMember).where(
                WorkspaceMember.workspace_id == workspace_id,
                WorkspaceMember.user_id == user_id,
            )
        )
        if member is None:
            raise WorkspaceValidationError("User is not a member")
        await db.delete(member)
        await db.commit()


workspace_service = WorkspaceService()
