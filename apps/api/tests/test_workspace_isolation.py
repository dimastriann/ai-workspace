"""Non-members must not reach any workspace-scoped resource."""

import uuid

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.database import ChatProject, Document, DocumentFolder, Workspace
from tests.conftest import grant_workspace_access


async def _seed(db: AsyncSession) -> dict[str, uuid.UUID]:
    workspace = Workspace(id=uuid.uuid4(), name="Unowned")
    db.add(workspace)
    await db.commit()
    document = Document(
        id=uuid.uuid4(),
        workspace_id=workspace.id,
        filename="secret.md",
        document_type="markdown",
        size_bytes=6,
        status="completed",
    )
    folder = DocumentFolder(id=uuid.uuid4(), workspace_id=workspace.id, name="Private")
    project = ChatProject(
        id=uuid.uuid4(), workspace_id=workspace.id, name="Hidden project"
    )
    db.add_all([document, folder, project])
    await db.commit()
    return {
        "workspace": workspace.id,
        "document": document.id,
        "folder": folder.id,
        "project": project.id,
    }


@pytest.mark.asyncio
async def test_non_member_is_denied_everywhere(
    member_client: AsyncClient, db_session: AsyncSession
) -> None:
    ids = await _seed(db_session)

    denied = [
        await member_client.get(f"/api/documents/{ids['workspace']}"),
        await member_client.get(f"/api/folders/{ids['workspace']}"),
        await member_client.delete(f"/api/documents/{ids['document']}"),
        await member_client.post(f"/api/documents/{ids['document']}/convert", json={}),
        await member_client.get(f"/api/documents/{ids['document']}/conversion"),
        await member_client.post(
            "/api/folders/",
            json={"workspace_id": str(ids["workspace"]), "name": "X"},
        ),
        await member_client.patch(
            f"/api/folders/{ids['folder']}", json={"name": "Renamed"}
        ),
        await member_client.delete(f"/api/folders/{ids['folder']}"),
        await member_client.get(f"/api/projects?workspace_id={ids['workspace']}"),
        await member_client.post(
            "/api/projects",
            json={"workspace_id": str(ids["workspace"]), "name": "Nope"},
        ),
        await member_client.patch(
            f"/api/projects/{ids['project']}", json={"name": "Renamed"}
        ),
        await member_client.post(
            "/api/chat/stream",
            json={
                "message": "hello",
                "workspace_id": str(ids["workspace"]),
            },
        ),
        await member_client.post(
            "/api/agents/runs",
            json={
                "workspace_id": str(ids["workspace"]),
                "instruction": "look inside",
            },
        ),
        await member_client.get(f"/api/workflows?workspace_id={ids['workspace']}"),
    ]

    assert [response.status_code for response in denied] == [404] * len(denied)


@pytest.mark.asyncio
async def test_member_gains_access_after_grant(
    member_client: AsyncClient, db_session: AsyncSession
) -> None:
    ids = await _seed(db_session)
    await grant_workspace_access(db_session, ids["workspace"])

    documents = await member_client.get(f"/api/documents/{ids['workspace']}")
    assert documents.status_code == 200

    folders = await member_client.get(f"/api/folders/{ids['workspace']}")
    assert folders.status_code == 200

    projects = await member_client.get(f"/api/projects?workspace_id={ids['workspace']}")
    assert projects.status_code == 200
    assert [project["name"] for project in projects.json()] == ["Hidden project"]

    workspace = await member_client.get(f"/api/workspaces/{ids['workspace']}")
    assert workspace.status_code == 200
