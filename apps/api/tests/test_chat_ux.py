"""Tests for chat UX endpoints: pagination, export, and feedback."""

import uuid

import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.database import ChatMessage, ChatSession, Workspace
from app.models.enums import Role
from app.services.auth_service import auth_service

PASSWORD = "password123"


async def _owned_session(
    db: AsyncSession, email: str = "member@example.com"
) -> ChatSession:
    user = await auth_service.get_user_by_email(email, db)
    assert user is not None
    workspace = Workspace(id=uuid.uuid4(), name="UX")
    db.add(workspace)
    await db.commit()
    session = ChatSession(
        id=uuid.uuid4(),
        workspace_id=workspace.id,
        user_id=user.id,
        title="Export me",
    )
    db.add(session)
    await db.commit()
    parent = None
    for index in range(5):
        message = ChatMessage(
            id=uuid.uuid4(),
            session_id=session.id,
            role="user" if index % 2 == 0 else "assistant",
            content=f"message {index}",
            parent_id=parent,
        )
        db.add(message)
        await db.commit()
        parent = message.id
    session.active_leaf_id = parent
    await db.commit()
    return session


@pytest.mark.asyncio
async def test_session_pagination(
    member_client: AsyncClient, db_session: AsyncSession
) -> None:
    session = await _owned_session(db_session)

    latest = await member_client.get(f"/api/chat/sessions/{session.id}?limit=2")
    assert latest.status_code == 200
    body = latest.json()
    assert [message["content"] for message in body["messages"]] == [
        "message 3",
        "message 4",
    ]
    assert body["has_more"] is True

    older = await member_client.get(
        f"/api/chat/sessions/{session.id}?limit=10&before={body['messages'][0]['id']}"
    )
    older_body = older.json()
    assert [message["content"] for message in older_body["messages"]] == [
        "message 0",
        "message 1",
        "message 2",
    ]
    assert older_body["has_more"] is False


@pytest.mark.asyncio
async def test_message_feedback_roundtrip(
    member_client: AsyncClient, db_session: AsyncSession
) -> None:
    session = await _owned_session(db_session)
    detail = (await member_client.get(f"/api/chat/sessions/{session.id}")).json()
    message_id = detail["messages"][1]["id"]

    rated = await member_client.patch(
        f"/api/chat/messages/{message_id}/feedback", json={"rating": "up"}
    )
    assert rated.status_code == 200
    assert rated.json()["feedback"] == "up"

    refreshed = (await member_client.get(f"/api/chat/sessions/{session.id}")).json()
    target = next(item for item in refreshed["messages"] if item["id"] == message_id)
    assert target["feedback"] == "up"

    cleared = await member_client.patch(
        f"/api/chat/messages/{message_id}/feedback", json={"rating": None}
    )
    assert cleared.status_code == 200
    assert cleared.json()["feedback"] is None


@pytest.mark.asyncio
async def test_feedback_rejects_foreign_message(
    member_client: AsyncClient, db_session: AsyncSession
) -> None:
    await auth_service.create_user(
        email="other-owner@example.com",
        password=PASSWORD,
        role=Role.MEMBER,
        db=db_session,
    )
    foreign = await _owned_session(db_session, email="other-owner@example.com")
    foreign_message = await db_session.scalar(
        select(ChatMessage.id).where(ChatMessage.session_id == foreign.id)
    )
    assert foreign_message is not None

    response = await member_client.patch(
        f"/api/chat/messages/{uuid.uuid4()}/feedback", json={"rating": "up"}
    )
    assert response.status_code == 404

    denied = await member_client.patch(
        f"/api/chat/messages/{foreign_message}/feedback", json={"rating": "up"}
    )
    assert denied.status_code == 404


@pytest.mark.asyncio
async def test_export_session_markdown(
    member_client: AsyncClient, db_session: AsyncSession
) -> None:
    session = await _owned_session(db_session)

    response = await member_client.get(f"/api/chat/sessions/{session.id}/export")

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/markdown")
    assert "attachment" in response.headers["content-disposition"]
    text = response.text
    assert text.startswith("# Export me")
    assert "## You" in text
    assert "## AI Workspace" in text
    assert "message 4" in text
