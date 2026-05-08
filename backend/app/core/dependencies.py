from __future__ import annotations

from datetime import datetime, timedelta, timezone
import google.auth.exceptions
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordBearer
from google.auth.transport.requests import Request as GoogleAuthRequest
from google.oauth2.credentials import Credentials
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.security import decrypt_token, encrypt_token, decode_token
from app.db.models import OAuthToken, User
from app.db.session import get_db
from app.providers.base import LLMProvider

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/token", auto_error=False)


def get_llm(request: Request) -> LLMProvider:
    """FastAPI dependency que devuelve el LLMProvider creado en lifespan."""
    return request.app.state.llm

GOOGLE_SCOPES = [
    "openid",
    "https://www.googleapis.com/auth/userinfo.email",
    "https://www.googleapis.com/auth/userinfo.profile",
    "https://www.googleapis.com/auth/gmail.readonly",
    "https://www.googleapis.com/auth/calendar.events",
    "https://www.googleapis.com/auth/drive.readonly",
]


async def get_current_user(
    token: str | None = Depends(oauth2_scheme),
    db: AsyncSession = Depends(get_db),
) -> User:
    if not token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")
    try:
        user_id = decode_token(token)
    except ValueError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")

    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found")
    return user


async def get_admin_user(current_user: User = Depends(get_current_user)) -> User:
    if not current_user.is_admin:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin access required")
    return current_user


async def get_current_oauth_token(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> str:
    result = await db.execute(select(OAuthToken).where(OAuthToken.user_id == current_user.id))
    oauth_token = result.scalar_one_or_none()
    if not oauth_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Google account not connected. Please authenticate with Google.",
        )

    # Renueva automáticamente si expira en menos de 5 minutos
    if oauth_token.expires_at <= datetime.now(timezone.utc) + timedelta(minutes=5):
        access_token = decrypt_token(oauth_token.access_token_enc)
        refresh_token = decrypt_token(oauth_token.refresh_token_enc) if oauth_token.refresh_token_enc else None

        creds = Credentials(
            token=access_token,
            refresh_token=refresh_token,
            token_uri="https://oauth2.googleapis.com/token",
            client_id=settings.GOOGLE_CLIENT_ID,
            client_secret=settings.GOOGLE_CLIENT_SECRET,
            scopes=GOOGLE_SCOPES,
        )
        try:
            creds.refresh(GoogleAuthRequest())
        except google.auth.exceptions.RefreshError:
            await db.delete(oauth_token)
            await db.commit()
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Google access revoked. Please reconnect.",
            )

        oauth_token.access_token_enc = encrypt_token(creds.token)
        if creds.refresh_token:
            oauth_token.refresh_token_enc = encrypt_token(creds.refresh_token)
        oauth_token.expires_at = creds.expiry.replace(tzinfo=timezone.utc)
        await db.commit()

        return creds.token

    return decrypt_token(oauth_token.access_token_enc)
