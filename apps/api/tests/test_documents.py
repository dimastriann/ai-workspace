"""
Tests for the Documents router endpoints.
"""

import uuid

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.database import Document, Workspace
from tests.conftest import grant_workspace_access


@pytest.mark.asyncio
async def test_list_documents_rejects_invalid_workspace_id(member_client: AsyncClient):
    """The workspace id path parameter must be a UUID."""
    response = await member_client.get("/api/documents/not-a-uuid")

    assert response.status_code == 422


@pytest.mark.asyncio
async def test_list_documents_normalizes_legacy_type(
    member_client: AsyncClient, db_session: AsyncSession
):
    """Legacy rows with a raw extension still serialize as a valid type."""
    workspace_id = uuid.uuid4()
    db_session.add(Workspace(id=workspace_id, name="Test Workspace"))
    await db_session.commit()
    await grant_workspace_access(db_session, workspace_id)

    db_session.add(
        Document(
            id=uuid.uuid4(),
            workspace_id=workspace_id,
            filename="notes.md",
            document_type="md",
            size_bytes=12,
            chunk_count=0,
            status="processing",
        )
    )
    await db_session.commit()

    response = await member_client.get(f"/api/documents/{workspace_id}")

    assert response.status_code == 200
    assert response.json()[0]["document_type"] == "markdown"
    assert response.json()[0]["status"] == "processing"
