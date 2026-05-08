from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

import google.auth.exceptions
import pytest
from fastapi import HTTPException
from httpx import ASGITransport, AsyncClient

from app import main
from app.core.dependencies import get_current_user, get_current_oauth_token, get_db
from app.core.security import decrypt_token, encrypt_token


def _make_db_with_token(oauth_token):
    """Return AsyncMock db whose execute() yields scalar_one_or_none() = oauth_token."""
    db = AsyncMock()
    result = MagicMock()
    result.scalar_one_or_none.return_value = oauth_token
    db.execute.return_value = result
    return db


async def test_logout_revokes_google_token():
    user = SimpleNamespace(id=uuid4())
    oauth_token = SimpleNamespace(
        user_id=user.id,
        access_token_enc=encrypt_token("fake-access-token"),
    )
    db = _make_db_with_token(oauth_token)

    async def override_user():
        return user

    async def override_db():
        yield db

    main.app.dependency_overrides[get_current_user] = override_user
    main.app.dependency_overrides[get_db] = override_db

    with patch("app.api.routes.auth.httpx.AsyncClient") as mock_cls:
        mock_client = AsyncMock()
        mock_cls.return_value.__aenter__.return_value = mock_client
        mock_client.post.return_value = MagicMock(status_code=200)

        async with AsyncClient(transport=ASGITransport(app=main.app), base_url="http://test") as client:
            response = await client.post("/api/auth/logout")

        mock_client.post.assert_awaited_once_with(
            "https://oauth2.googleapis.com/revoke",
            params={"token": "fake-access-token"},
            headers={"Content-Type": "application/x-www-form-urlencoded"},
        )

    main.app.dependency_overrides.clear()

    assert response.status_code == 200
    db.delete.assert_called_once_with(oauth_token)
    db.commit.assert_awaited()


async def test_logout_tolerates_revocation_failure():
    user = SimpleNamespace(id=uuid4())
    oauth_token = SimpleNamespace(
        user_id=user.id,
        access_token_enc=encrypt_token("fake-access-token"),
    )
    db = _make_db_with_token(oauth_token)

    async def override_user():
        return user

    async def override_db():
        yield db

    main.app.dependency_overrides[get_current_user] = override_user
    main.app.dependency_overrides[get_db] = override_db

    with patch("app.api.routes.auth.httpx.AsyncClient") as mock_cls:
        mock_client = AsyncMock()
        mock_cls.return_value.__aenter__.return_value = mock_client
        mock_client.post.side_effect = Exception("network error")

        async with AsyncClient(transport=ASGITransport(app=main.app), base_url="http://test") as client:
            response = await client.post("/api/auth/logout")

    main.app.dependency_overrides.clear()

    assert response.status_code == 200
    db.delete.assert_called_once_with(oauth_token)
    db.commit.assert_awaited()


async def test_refresh_error_raises_401():
    user = SimpleNamespace(id=uuid4())
    now = datetime.now(timezone.utc)

    oauth_token = SimpleNamespace(
        user_id=user.id,
        access_token_enc=encrypt_token("old-access"),
        refresh_token_enc=encrypt_token("old-refresh"),
        expires_at=now - timedelta(minutes=10),
    )
    db = _make_db_with_token(oauth_token)

    with patch("app.core.dependencies.Credentials") as mock_creds_class:
        mock_creds = MagicMock()
        mock_creds.refresh.side_effect = google.auth.exceptions.RefreshError("revoked")
        mock_creds_class.return_value = mock_creds

        with pytest.raises(HTTPException) as exc_info:
            await get_current_oauth_token(current_user=user, db=db)

    assert exc_info.value.status_code == 401
    assert "reconnect" in exc_info.value.detail.lower()
    db.delete.assert_called_once_with(oauth_token)
    db.commit.assert_awaited()


async def test_refresh_token_rotation_captured():
    user = SimpleNamespace(id=uuid4())
    now = datetime.now(timezone.utc)
    new_expiry = (now + timedelta(hours=1)).replace(tzinfo=None)

    oauth_token = SimpleNamespace(
        user_id=user.id,
        access_token_enc=encrypt_token("old-access"),
        refresh_token_enc=encrypt_token("old-refresh"),
        expires_at=now - timedelta(minutes=10),
    )
    db = _make_db_with_token(oauth_token)

    with patch("app.core.dependencies.Credentials") as mock_creds_class:
        mock_creds = MagicMock()
        mock_creds.token = "new-access-token"
        mock_creds.refresh_token = "new-refresh-token"
        mock_creds.expiry = new_expiry
        mock_creds_class.return_value = mock_creds

        result = await get_current_oauth_token(current_user=user, db=db)

    assert result == "new-access-token"
    assert decrypt_token(oauth_token.refresh_token_enc) == "new-refresh-token"
    db.commit.assert_awaited()
