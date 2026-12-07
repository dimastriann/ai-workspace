"""Tests for the RAG reindex endpoints."""

import uuid

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.database import Job
from app.services.settings_service import settings_service
from tests.test_mcp import _login_admin


@pytest.mark.asyncio
async def test_reindex_requires_feature_flag(
    auth_client: AsyncClient, db_session: AsyncSession
) -> None:
    await _login_admin(auth_client, db_session)

    response = await auth_client.post("/api/rag/reindex")

    assert response.status_code == 400


@pytest.mark.asyncio
async def test_reindex_queues_job(
    auth_client: AsyncClient, db_session: AsyncSession
) -> None:
    await _login_admin(auth_client, db_session)
    await settings_service.set("features.vector_rag", True, db_session)

    response = await auth_client.post("/api/rag/reindex")

    assert response.status_code == 202, response.text
    body = response.json()
    assert body["status"] == "pending"

    job = await db_session.get(Job, uuid.UUID(body["job_id"]))
    assert job is not None
    assert job.kind == "rag.reindex"

    status = await auth_client.get(f"/api/rag/reindex/{body['job_id']}")
    assert status.status_code == 200
    assert status.json()["job_id"] == body["job_id"]


@pytest.mark.asyncio
async def test_reindex_rejects_non_admin(member_client: AsyncClient) -> None:
    response = await member_client.post("/api/rag/reindex")
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_reindex_status_unknown_job(
    auth_client: AsyncClient, db_session: AsyncSession
) -> None:
    await _login_admin(auth_client, db_session)

    response = await auth_client.get(
        "/api/rag/reindex/00000000-0000-0000-0000-000000000000"
    )

    assert response.status_code == 404
