"""
AI Workspace API — RAG Router

Retrieval administration: semantic index backfills.
"""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db_session
from app.dependencies import require_admin, require_member, require_same_origin
from app.models.database import Job, User
from app.models.rag import ReindexResponse, ReindexStatus
from app.services.audit_service import audit_service
from app.services.job_service import job_service
from app.services.settings_service import settings_service

router = APIRouter()


@router.post("/query")
async def rag_query(_user: User = Depends(require_member)) -> dict:
    """Submit a RAG query against uploaded documents.

    Chat is the supported RAG surface; this endpoint stays a stub.
    """
    return {
        "status": "stub",
        "message": "Use the chat endpoints for retrieval-augmented answers.",
    }


@router.post(
    "/reindex", response_model=ReindexResponse, status_code=status.HTTP_202_ACCEPTED
)
async def reindex(
    request: Request,
    workspace_id: UUID | None = Query(None),
    db: AsyncSession = Depends(get_db_session),
    admin: User = Depends(require_admin),
    _: None = Depends(require_same_origin),
) -> ReindexResponse:
    """Queue a semantic reindex job for all or one workspace."""
    if not await settings_service.get("features.vector_rag", db):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Semantic retrieval is disabled; enable features.vector_rag",
        )

    job = await job_service.enqueue(
        db,
        kind="rag.reindex",
        payload={"workspace_id": str(workspace_id) if workspace_id else None},
        max_attempts=1,
    )
    await audit_service.record(
        db,
        action="rag.reindex",
        actor_id=admin.id,
        target=str(workspace_id) if workspace_id else "all",
        details={"job_id": str(job.id)},
        ip=request.client.host if request.client else None,
    )
    return ReindexResponse(job_id=str(job.id), status=job.status)


@router.get("/reindex/{job_id}", response_model=ReindexStatus)
async def reindex_status(
    job_id: UUID,
    db: AsyncSession = Depends(get_db_session),
    _admin: User = Depends(require_admin),
) -> ReindexStatus:
    """Return the status of a reindex job."""
    job = await db.get(Job, job_id)
    if job is None or job.kind != "rag.reindex":
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Reindex job not found"
        )
    return ReindexStatus(job_id=str(job.id), status=job.status, error=job.last_error)
