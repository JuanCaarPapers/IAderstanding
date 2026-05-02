from __future__ import annotations

from datetime import datetime, timedelta, timezone
from functools import lru_cache
from uuid import UUID

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.security import create_access_token, decrypt_token, encrypt_token, decode_token
from app.db.models import OAuthToken, User
from app.db.session import get_db
from app.providers import get_llm_provider
from app.providers.base import LLMProvider

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/token", auto_error=False)


# ---------------------------------------------------------------------------
# LLM Provider — singleton por proceso, se crea una sola vez
# ---------------------------------------------------------------------------


@lru_cache(maxsize=1)
def _build_llm_provider() -> LLMProvider:
    """Crea el LLMProvider configurado en settings.LLM_PROVIDER.

    Cacheado con lru_cache para que el cliente (AsyncAnthropic / AsyncOpenAI / genai.Client)
    se instancie una sola vez por proceso. En tests se sobreescribe con dependency_overrides.
    """
    return get_llm_provider(settings)


def get_llm() -> LLMProvider:
    """FastAPI dependency que devuelve el LLMProvider activo."""
    return _build_llm_provider()

GOOGLE_SCOPES = [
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
        creds.refresh(Request())

        oauth_token.access_token_enc = encrypt_token(creds.token)
        if creds.refresh_token:
            oauth_token.refresh_token_enc = encrypt_token(creds.refresh_token)
        oauth_token.expires_at = creds.expiry.replace(tzinfo=timezone.utc)
        await db.commit()

        return creds.token

    return decrypt_token(oauth_token.access_token_enc)
