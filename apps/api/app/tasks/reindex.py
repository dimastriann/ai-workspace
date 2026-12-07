"""Background handler that backfills the semantic index."""

from typing import Any
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.services.vector_service import vector_service


async def process_reindex(db: AsyncSession, payload: dict[str, Any]) -> None:
    """Embed all completed documents, optionally scoped to one workspace."""
    workspace_id = payload.get("workspace_id")
    await vector_service.reindex(db, UUID(str(workspace_id)) if workspace_id else None)
