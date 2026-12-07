"""Tests for workspace listing and document counts."""

import uuid
from pathlib import Path

from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.database import Document, Workspace, WorkspaceMember
from app.services.auth_service import auth_service


async def test_list_workspaces_with_documents(
    member_client: AsyncClient, db_session: AsyncSession
) -> None:
    workspace = Workspace(id=uuid.uuid4(), name="Test Workspace")
    db_session.add(workspace)
    await db_session.commit()

    member = await auth_service.get_user_by_email("member@example.com", db_session)
    assert member is not None
    db_session.add(WorkspaceMember(workspace_id=workspace.id, user_id=member.id))
    await db_session.commit()

    db_session.add(
        Document(
            id=uuid.uuid4(),
            workspace_id=workspace.id,
            filename="notes.md",
            document_type="markdown",
            size_bytes=5,
            chunk_count=0,
            status="processing",
        )
    )
    await db_session.commit()

    listed = await member_client.get("/api/workspaces/")

    assert listed.status_code == 200
    assert listed.json()[0]["document_count"] == 1

    detail = await member_client.get(f"/api/workspaces/{workspace.id}")

    assert detail.status_code == 200
    assert detail.json()["document_count"] == 1


async def test_create_workspace_writes_runtime_readme(
    member_client: AsyncClient, tmp_path: Path, monkeypatch
) -> None:
    monkeypatch.setattr("app.services.workspace_service.UPLOADS_ROOT", tmp_path)

    created = await member_client.post(
        "/api/workspaces/",
        json={"name": "Runtime WS", "description": "Visible in the IDE"},
    )

    assert created.status_code == 200
    workspace_id = created.json()["id"]
    readme = (tmp_path / workspace_id / "README.md").read_text(encoding="utf-8")
    assert "# Runtime WS" in readme
    assert "Visible in the IDE" in readme
