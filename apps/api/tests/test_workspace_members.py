"""Tests for workspace membership and access isolation."""

import uuid

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.database import Workspace, WorkspaceMember
from app.models.enums import Role
from app.services.auth_service import auth_service

PASSWORD = "password123"


async def _seed_workspace(db: AsyncSession, name: str) -> Workspace:
    workspace = Workspace(id=uuid.uuid4(), name=name)
    db.add(workspace)
    await db.commit()
    return workspace


@pytest.mark.asyncio
async def test_creator_becomes_member(
    member_client: AsyncClient, db_session: AsyncSession
) -> None:
    created = await member_client.post(
        "/api/workspaces/", json={"name": "Team space", "description": ""}
    )
    assert created.status_code == 200, created.text
    workspace_id = created.json()["id"]

    members = await member_client.get(f"/api/workspaces/{workspace_id}/members")
    assert members.status_code == 200
    emails = [item["email"] for item in members.json()]
    assert emails == ["member@example.com"]

    member = await auth_service.get_user_by_email("member@example.com", db_session)
    assert member is not None
    membership = await db_session.scalar(select_member(workspace_id, member.id))
    assert membership is not None


def select_member(workspace_id: str, user_id):
    from sqlalchemy import select

    return select(WorkspaceMember.id).where(
        WorkspaceMember.workspace_id == uuid.UUID(workspace_id),
        WorkspaceMember.user_id == user_id,
    )


@pytest.mark.asyncio
async def test_members_only_see_their_workspaces(
    member_client: AsyncClient, db_session: AsyncSession
) -> None:
    member = await auth_service.get_user_by_email("member@example.com", db_session)
    assert member is not None
    shared = await _seed_workspace(db_session, "Shared")
    private = await _seed_workspace(db_session, "Private")
    db_session.add(WorkspaceMember(workspace_id=shared.id, user_id=member.id))
    await db_session.commit()

    listed = await member_client.get("/api/workspaces/")
    assert listed.status_code == 200
    names = [workspace["name"] for workspace in listed.json()]
    assert names == ["Shared"]

    denied = await member_client.get(f"/api/workspaces/{private.id}")
    assert denied.status_code == 404

    allowed = await member_client.get(f"/api/workspaces/{shared.id}")
    assert allowed.status_code == 200


@pytest.mark.asyncio
async def test_admin_sees_all_workspaces(
    member_client: AsyncClient, db_session: AsyncSession
) -> None:
    await _seed_workspace(db_session, "Unowned")
    await auth_service.create_user(
        email="ws-admin@example.com",
        password=PASSWORD,
        role=Role.ADMIN,
        db=db_session,
    )
    login = await member_client.post(
        "/api/auth/login",
        json={"email": "ws-admin@example.com", "password": PASSWORD},
    )
    assert login.status_code == 200

    listed = await member_client.get("/api/workspaces/")
    assert listed.status_code == 200
    assert "Unowned" in [workspace["name"] for workspace in listed.json()]


@pytest.mark.asyncio
async def test_admin_manages_members(
    member_client: AsyncClient, db_session: AsyncSession
) -> None:
    await auth_service.create_user(
        email="owner-admin@example.com",
        password=PASSWORD,
        role=Role.ADMIN,
        db=db_session,
    )
    teammate = await auth_service.create_user(
        email="teammate@example.com",
        password=PASSWORD,
        role=Role.MEMBER,
        db=db_session,
    )
    workspace = await _seed_workspace(db_session, "Managed")

    login = await member_client.post(
        "/api/auth/login",
        json={"email": "owner-admin@example.com", "password": PASSWORD},
    )
    assert login.status_code == 200

    added = await member_client.post(
        f"/api/workspaces/{workspace.id}/members", json={"email": teammate.email}
    )
    assert added.status_code == 201, added.text
    assert added.json()["user_id"] == str(teammate.id)

    duplicate = await member_client.post(
        f"/api/workspaces/{workspace.id}/members", json={"email": teammate.email}
    )
    assert duplicate.status_code == 400

    unknown = await member_client.post(
        f"/api/workspaces/{workspace.id}/members",
        json={"email": "ghost@example.com"},
    )
    assert unknown.status_code == 400

    members = await member_client.get(f"/api/workspaces/{workspace.id}/members")
    assert [item["email"] for item in members.json()] == [teammate.email]

    removed = await member_client.delete(
        f"/api/workspaces/{workspace.id}/members/{teammate.id}"
    )
    assert removed.status_code == 204

    again = await member_client.delete(
        f"/api/workspaces/{workspace.id}/members/{teammate.id}"
    )
    assert again.status_code == 404


@pytest.mark.asyncio
async def test_member_cannot_manage_members(
    member_client: AsyncClient, db_session: AsyncSession
) -> None:
    workspace = await _seed_workspace(db_session, "Locked")

    response = await member_client.post(
        f"/api/workspaces/{workspace.id}/members",
        json={"email": "member@example.com"},
    )

    assert response.status_code == 403
