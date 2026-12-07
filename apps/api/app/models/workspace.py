"""
AI Workspace API — Workspace Models

Pydantic schemas for workspace management.
Each workspace provides an isolated knowledge base.
"""

from datetime import datetime

from pydantic import BaseModel, Field


class WorkspaceCreate(BaseModel):
    """Request body for creating a new workspace."""

    name: str = Field(..., min_length=1, max_length=100)
    description: str = ""


class WorkspaceResponse(BaseModel):
    """Workspace metadata response."""

    id: str
    name: str
    description: str
    document_count: int = 0
    created_at: datetime
    updated_at: datetime


class WorkspaceMemberAdd(BaseModel):
    """Grant a user access to a workspace."""

    email: str = Field(..., min_length=3, max_length=320)


class WorkspaceMemberResponse(BaseModel):
    """A user with access to a workspace."""

    user_id: str
    email: str
    role: str
    created_at: datetime
