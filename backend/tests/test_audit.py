"""Tests para GET /api/audit."""
from __future__ import annotations

import uuid
from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

from httpx import ASGITransport, AsyncClient

from app import main
from app.core.dependencies import get_current_user, get_db
from app.db.models import AuditLog


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _make_user(user_id: uuid.UUID | None = None):
    u = SimpleNamespace(id=user_id or uuid.uuid4())
    return u


def _make_audit_log(
    user_id: uuid.UUID,
    module: str = "digest",
    tokens_input: int = 100,
    tokens_output: int = 50,
    tokens_cached: int = 0,
    error: str | None = None,
    created_at: datetime | None = None,
) -> MagicMock:
    log = MagicMock(spec=AuditLog)
    log.id = uuid.uuid4()
    log.user_id = user_id
    log.module = module
    log.sources = [{"type": "email", "id": "abc", "label": "Test email"}]
    log.tokens_input = tokens_input
    log.tokens_output = tokens_output
    log.tokens_cached = tokens_cached
    log.error = error
    log.created_at = created_at or datetime.now(timezone.utc)
    return log


def _make_db(logs: list) -> AsyncMock:
    db = AsyncMock()
    scalars_mock = MagicMock()
    scalars_mock.all.return_value = logs
    result_mock = MagicMock()
    result_mock.scalars.return_value = scalars_mock
    db.execute = AsyncMock(return_value=result_mock)
    return db


def _override(user, db):
    async def override_user():
        return user

    async def override_db():
        yield db

    main.app.dependency_overrides[get_current_user] = override_user
    main.app.dependency_overrides[get_db] = override_db


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------


class TestGetAuditLogs:
    async def test_returns_empty_list_when_no_logs(self):
        user = _make_user()
        _override(user, _make_db([]))

        async with AsyncClient(transport=ASGITransport(app=main.app), base_url="http://test") as client:
            response = await client.get("/api/audit", headers={"Authorization": "Bearer fake"})

        main.app.dependency_overrides.clear()
        assert response.status_code == 200
        assert response.json() == []

    async def test_returns_logs_for_user(self):
        user = _make_user()
        log = _make_audit_log(user_id=user.id)
        _override(user, _make_db([log]))

        async with AsyncClient(transport=ASGITransport(app=main.app), base_url="http://test") as client:
            response = await client.get("/api/audit", headers={"Authorization": "Bearer fake"})

        main.app.dependency_overrides.clear()
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 1
        assert data[0]["module"] == "digest"
        assert data[0]["tokens_input"] == 100
        assert data[0]["tokens_output"] == 50

    async def test_returns_error_field_when_log_has_error(self):
        user = _make_user()
        log = _make_audit_log(user_id=user.id, error="API timeout")
        _override(user, _make_db([log]))

        async with AsyncClient(transport=ASGITransport(app=main.app), base_url="http://test") as client:
            response = await client.get("/api/audit", headers={"Authorization": "Bearer fake"})

        main.app.dependency_overrides.clear()
        assert response.status_code == 200
        assert response.json()[0]["error"] == "API timeout"

    async def test_returns_null_error_when_no_error(self):
        user = _make_user()
        log = _make_audit_log(user_id=user.id, error=None)
        _override(user, _make_db([log]))

        async with AsyncClient(transport=ASGITransport(app=main.app), base_url="http://test") as client:
            response = await client.get("/api/audit", headers={"Authorization": "Bearer fake"})

        main.app.dependency_overrides.clear()
        assert response.json()[0]["error"] is None

    async def test_requires_auth(self):
        main.app.dependency_overrides.clear()

        async with AsyncClient(transport=ASGITransport(app=main.app), base_url="http://test") as client:
            response = await client.get("/api/audit")

        assert response.status_code == 401

    async def test_includes_sources_in_response(self):
        user = _make_user()
        log = _make_audit_log(user_id=user.id)
        _override(user, _make_db([log]))

        async with AsyncClient(transport=ASGITransport(app=main.app), base_url="http://test") as client:
            response = await client.get("/api/audit", headers={"Authorization": "Bearer fake"})

        main.app.dependency_overrides.clear()
        sources = response.json()[0]["sources"]
        assert isinstance(sources, list)
        assert sources[0]["type"] == "email"
