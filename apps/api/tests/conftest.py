"""
AI Workspace API — Test Fixtures

Shared pytest fixtures for the test suite.
"""

from collections.abc import AsyncGenerator
from http.cookiejar import CookieJar, DefaultCookiePolicy

import httpx
import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import event
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

from app.config import settings as app_settings
from app.core.database import get_db_session
from app.core.rate_limit import rate_limiter
from app.main import app
from app.models.database import Base, WorkspaceMember
from app.models.enums import Role
from app.services.auth_service import auth_service

app_settings.session_cookie_domain = None


class AllowLocalhostSubdomainPolicy(DefaultCookiePolicy):
    """Accept domain cookies emitted for shared test origins."""

    def set_ok_domain(self, cookie, request):
        return True

    def domain_return_ok(self, domain, request):
        return True

    def return_ok_domain(self, cookie, request):
        return True


class AllowLocalhostSubdomainJar(CookieJar):
    def __init__(self) -> None:
        super().__init__(policy=AllowLocalhostSubdomainPolicy())


MEMBER_EMAIL = "member@example.com"
VIEWER_EMAIL = "viewer@example.com"
TEST_PASSWORD = "password123"


@pytest.fixture
async def client():
    """Async HTTP client for testing FastAPI endpoints."""
    transport = ASGITransport(app=app)
    client = AsyncClient(
        transport=transport,
        base_url="http://test",
        cookies=httpx.Cookies(AllowLocalhostSubdomainJar()),
    )
    yield client


@pytest_asyncio.fixture
async def db_session() -> AsyncGenerator[AsyncSession]:
    """In-memory SQLite session with the full schema."""
    engine = create_async_engine(
        "sqlite+aiosqlite://",
        poolclass=StaticPool,
        connect_args={"check_same_thread": False},
    )

    @event.listens_for(engine.sync_engine, "connect")
    def _enable_sqlite_fk(dbapi_connection, _record):  # pragma: no cover - setup
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    session_factory = async_sessionmaker(
        engine, class_=AsyncSession, expire_on_commit=False
    )
    async with session_factory() as session:
        yield session

    await engine.dispose()


@pytest_asyncio.fixture
async def auth_client(db_session: AsyncSession) -> AsyncGenerator[AsyncClient]:
    """HTTP client whose database dependency uses the SQLite session."""

    async def override_db() -> AsyncGenerator[AsyncSession]:
        yield db_session

    app.dependency_overrides[get_db_session] = override_db
    transport = ASGITransport(app=app)
    jar = AllowLocalhostSubdomainJar()
    client = AsyncClient(
        transport=transport,
        base_url="http://test",
        cookies=httpx.Cookies(jar),
    )
    yield client
    app.dependency_overrides.clear()


async def _create_and_login(
    client: AsyncClient, db_session: AsyncSession, email: str, role: Role
) -> None:
    await auth_service.create_user(
        email=email, password=TEST_PASSWORD, role=role, db=db_session
    )
    response = await client.post(
        "/api/auth/login", json={"email": email, "password": TEST_PASSWORD}
    )
    assert response.status_code == 200


@pytest_asyncio.fixture
async def member_client(
    auth_client: AsyncClient, db_session: AsyncSession
) -> AsyncGenerator[AsyncClient]:
    await _create_and_login(auth_client, db_session, MEMBER_EMAIL, Role.MEMBER)
    yield auth_client


@pytest_asyncio.fixture
async def viewer_client(
    auth_client: AsyncClient, db_session: AsyncSession
) -> AsyncGenerator[AsyncClient]:
    await _create_and_login(auth_client, db_session, VIEWER_EMAIL, Role.VIEWER)
    yield auth_client


@pytest.fixture(autouse=True)
def reset_rate_limits(monkeypatch: pytest.MonkeyPatch):
    """Keep rate limiting off by default; tests opt in explicitly."""
    monkeypatch.setattr(app_settings, "rate_limit_enabled", False)
    rate_limiter.reset()
    yield
    rate_limiter.reset()


async def grant_workspace_access(
    db_session: AsyncSession,
    workspace_id,
    email: str = MEMBER_EMAIL,
) -> None:
    """Give a test user membership so workspace endpoints allow access.

    No-op when the user does not exist in the test database.
    """
    user = await auth_service.get_user_by_email(email, db_session)
    if user is None:
        return
    db_session.add(WorkspaceMember(workspace_id=workspace_id, user_id=user.id))
    await db_session.commit()
