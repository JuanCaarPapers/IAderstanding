from datetime import datetime, timezone

import httpx
from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import RedirectResponse
from google.oauth2 import id_token
from google.auth.transport import requests as google_requests
from google_auth_oauthlib.flow import Flow
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.dependencies import get_current_user, GOOGLE_SCOPES
from app.core.security import create_access_token, decrypt_token, encrypt_token
from app.db.models import OAuthToken, User
from app.db.session import get_db

router = APIRouter(prefix="/api/auth", tags=["auth"])


def _build_flow() -> Flow:
    return Flow.from_client_config(
        client_config={
            "web": {
                "client_id": settings.GOOGLE_CLIENT_ID,
                "client_secret": settings.GOOGLE_CLIENT_SECRET,
                "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                "token_uri": "https://oauth2.googleapis.com/token",
                "redirect_uris": [settings.GOOGLE_REDIRECT_URI],
            }
        },
        scopes=GOOGLE_SCOPES,
        redirect_uri=settings.GOOGLE_REDIRECT_URI,
    )


@router.get("/google")
async def auth_google():
    flow = _build_flow()
    auth_url, _ = flow.authorization_url(
        access_type="offline",
        include_granted_scopes="true",
        prompt="consent",
    )
    return RedirectResponse(url=auth_url)


@router.get("/google/callback")
async def auth_google_callback(
    code: str,
    db: AsyncSession = Depends(get_db),
):
    flow = _build_flow()
    try:
        flow.fetch_token(code=code)
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"OAuth error: {exc}")

    creds = flow.credentials
    # Obtiene info del usuario desde el id_token
    id_info = id_token.verify_oauth2_token(
        creds.id_token,
        google_requests.Request(),
        settings.GOOGLE_CLIENT_ID,
    )
    email = id_info["email"]
    name = id_info.get("name", email.split("@")[0])

    # Upsert usuario
    result = await db.execute(select(User).where(User.email == email))
    user = result.scalar_one_or_none()
    if not user:
        user = User(email=email, name=name)
        db.add(user)
        await db.flush()

    # Upsert token — cifrado con Fernet
    result = await db.execute(select(OAuthToken).where(OAuthToken.user_id == user.id))
    oauth_token = result.scalar_one_or_none()
    expires_at = creds.expiry.replace(tzinfo=timezone.utc) if creds.expiry else datetime.now(timezone.utc)

    if not oauth_token:
        oauth_token = OAuthToken(
            user_id=user.id,
            access_token_enc=encrypt_token(creds.token),
            refresh_token_enc=encrypt_token(creds.refresh_token) if creds.refresh_token else None,
            expires_at=expires_at,
            scopes=" ".join(GOOGLE_SCOPES),
        )
        db.add(oauth_token)
    else:
        oauth_token.access_token_enc = encrypt_token(creds.token)
        if creds.refresh_token:
            oauth_token.refresh_token_enc = encrypt_token(creds.refresh_token)
        oauth_token.expires_at = expires_at

    await db.commit()

    jwt_token = create_access_token(user.id)
    return RedirectResponse(url=f"{settings.FRONTEND_URL}/auth/callback?token={jwt_token}")


class UserResponse(BaseModel):
    id: str
    email: str
    name: str
    is_admin: bool


@router.get("/me", response_model=UserResponse)
async def get_me(current_user: User = Depends(get_current_user)):
    return UserResponse(
        id=str(current_user.id),
        email=current_user.email,
        name=current_user.name,
        is_admin=current_user.is_admin,
    )


@router.post("/logout")
async def logout(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(OAuthToken).where(OAuthToken.user_id == current_user.id))
    oauth_token = result.scalar_one_or_none()

    if oauth_token:
        try:
            access_token = decrypt_token(oauth_token.access_token_enc)
            async with httpx.AsyncClient() as client:
                await client.post(
                    "https://oauth2.googleapis.com/revoke",
                    params={"token": access_token},
                    headers={"Content-Type": "application/x-www-form-urlencoded"},
                )
        except Exception:
            pass  # Best-effort revocation; always delete from DB regardless
        await db.delete(oauth_token)
        await db.commit()

    return {"message": "Logged out successfully"}
