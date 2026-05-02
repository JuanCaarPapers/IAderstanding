"""Endpoint GET /api/digest — genera el digest diario del ejecutivo."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_oauth_token, get_current_user, get_llm
from app.db.models import User
from app.db.session import get_db
from app.providers.base import LLMProvider
from app.schemas import Source
from app.services.digest import generate_digest

router = APIRouter(prefix="/api/digest", tags=["digest"])


class DigestResponse(BaseModel):
    content: str
    sources: list[Source]


@router.get("", response_model=DigestResponse)
async def get_digest(
    current_user: User = Depends(get_current_user),
    access_token: str = Depends(get_current_oauth_token),
    llm: LLMProvider = Depends(get_llm),
    db: AsyncSession = Depends(get_db),
) -> DigestResponse:
    """Genera el digest diario: correos sin leer + agenda de hoy → síntesis IA.

    Requiere autenticación JWT + Google OAuth conectado.
    """
    try:
        result = await generate_digest(
            user=current_user,
            access_token=access_token,
            llm=llm,
            db=db,
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Error generando el digest: {exc}",
        )

    return DigestResponse(content=result.content, sources=result.sources)
