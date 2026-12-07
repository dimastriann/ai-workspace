"""
AI Workspace API — Workspace Router

Endpoints for workspace life-cycle management and membership.
"""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db_session
from app.core.errors import WorkspaceValidationError
from app.dependencies import (
    require_admin,
    require_member,
    require_same_origin,
    require_viewer,
    require_workspace_access,
)
from app.models.database import User
from app.models.workspace import (
    WorkspaceCreate,
    WorkspaceMemberAdd,
    WorkspaceMemberResponse,
    WorkspaceResponse,
)
from app.services.audit_service import audit_service
from app.services.workspace_service import workspace_service

router = APIRouter()


def _response(ws) -> WorkspaceResponse:
    return WorkspaceResponse(
        id=str(ws.id),
        name=ws.name,
        description=ws.description or "",
        document_count=len(ws.documents) if ws.documents is not None else 0,
        created_at=ws.created_at,
        updated_at=ws.updated_at,
    )


@router.post("/", response_model=WorkspaceResponse)
async def create_workspace(
    data: WorkspaceCreate,
    db: AsyncSession = Depends(get_db_session),
    user: User = Depends(require_member),
):
    """Create a new workspace; the creator becomes a member."""
    ws = await workspace_service.create_workspace(data, user, db)
    return WorkspaceResponse(
        id=str(ws.id),
        name=ws.name,
        description=ws.description or "",
        document_count=0,
        created_at=ws.created_at,
        updated_at=ws.updated_at,
    )


@router.get("/", response_model=list[WorkspaceResponse])
async def list_workspaces(
    db: AsyncSession = Depends(get_db_session),
    user: User = Depends(require_viewer),
):
    """List workspaces the user can access."""
    workspaces = await workspace_service.list_workspaces(user, db)
    return [_response(ws) for ws in workspaces]


@router.get("/{workspace_id}", response_model=WorkspaceResponse)
async def get_workspace(
    workspace_id: UUID,
    db: AsyncSession = Depends(get_db_session),
    user: User = Depends(require_viewer),
):
    """Get workspace details."""
    await require_workspace_access(user, workspace_id, db)
    ws = await workspace_service.get_workspace(workspace_id, db)
    if not ws:
        raise HTTPException(status_code=404, detail="Workspace not found")
    return _response(ws)


@router.get("/{workspace_id}/members", response_model=list[WorkspaceMemberResponse])
async def list_members(
    workspace_id: UUID,
    db: AsyncSession = Depends(get_db_session),
    user: User = Depends(require_viewer),
):
    """List users with access to a workspace."""
    await require_workspace_access(user, workspace_id, db)
    members = await workspace_service.list_members(workspace_id, db)
    return [
        WorkspaceMemberResponse(
            user_id=str(member_user.id),
            email=member_user.email,
            role=member_user.role,
            created_at=member.created_at,
        )
        for member_user, member in members
    ]


@router.post(
    "/{workspace_id}/members",
    response_model=WorkspaceMemberResponse,
    status_code=status.HTTP_201_CREATED,
)
async def add_member(
    workspace_id: UUID,
    data: WorkspaceMemberAdd,
    request: Request,
    db: AsyncSession = Depends(get_db_session),
    admin: User = Depends(require_admin),
    _: None = Depends(require_same_origin),
):
    """Grant a user access to a workspace."""
    try:
        member_user, member = await workspace_service.add_member(
            workspace_id, data.email, db
        )
    except WorkspaceValidationError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)
        ) from exc
    await audit_service.record(
        db,
        action="workspace.member_add",
        actor_id=admin.id,
        target=str(workspace_id),
        details={"user_id": str(member_user.id), "email": member_user.email},
        ip=request.client.host if request.client else None,
    )
    return WorkspaceMemberResponse(
        user_id=str(member_user.id),
        email=member_user.email,
        role=member_user.role,
        created_at=member.created_at,
    )


@router.delete(
    "/{workspace_id}/members/{user_id}", status_code=status.HTTP_204_NO_CONTENT
)
async def remove_member(
    workspace_id: UUID,
    user_id: UUID,
    request: Request,
    db: AsyncSession = Depends(get_db_session),
    admin: User = Depends(require_admin),
    _: None = Depends(require_same_origin),
):
    """Revoke a user's access to a workspace."""
    try:
        await workspace_service.remove_member(workspace_id, user_id, db)
    except WorkspaceValidationError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)
        ) from exc
    await audit_service.record(
        db,
        action="workspace.member_remove",
        actor_id=admin.id,
        target=str(workspace_id),
        details={"user_id": str(user_id)},
        ip=request.client.host if request.client else None,
    )
    return None
