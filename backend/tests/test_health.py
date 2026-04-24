import pytest
from httpx import ASGITransport, AsyncClient
from unittest.mock import AsyncMock, patch
from sqlalchemy.ext.asyncio import AsyncSession

from app.main import app
from app.db.session import get_db


async def mock_db_ok():
    session = AsyncMock(spec=AsyncSession)
    yield session


async def mock_db_down():
    session = AsyncMock(spec=AsyncSession)
    session.execute.side_effect = Exception("DB down")
    yield session


@pytest.mark.asyncio
async def test_health_ok():
    app.dependency_overrides[get_db] = mock_db_ok
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get("/api/health")
    app.dependency_overrides.clear()

    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert "version" in data


@pytest.mark.asyncio
async def test_health_db_down():
    app.dependency_overrides[get_db] = mock_db_down
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get("/api/health")
    app.dependency_overrides.clear()

    assert response.status_code == 503
    assert response.json()["db"] == "disconnected"
