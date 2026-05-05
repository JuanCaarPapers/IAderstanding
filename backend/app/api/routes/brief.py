"""Endpoint GET /api/brief/{event_id} — genera el briefing previo a una reunión."""
from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_oauth_token, get_current_user, get_llm
from app.db.models import User
from app.db.session import get_db
from app.providers.base import LLMProvider
from app.schemas import Source
from app.services.brief import EventNotFoundError, generate_brief

router = APIRouter(prefix="/api/brief", tags=["brief"])


class BriefResponse(BaseModel):
    content: str
    generated_at: datetime
    event_id: str
    event_title: str
    project_id: str | None = None
    project_name: str | None = None
    sources: list[Source]


@router.get("/{event_id}", response_model=BriefResponse)
async def get_brief(
    event_id: str,
    current_user: User = Depends(get_current_user),
    access_token: str = Depends(get_current_oauth_token),
    llm: LLMProvider = Depends(get_llm),
    db: AsyncSession = Depends(get_db),
) -> BriefResponse:
    """Genera el briefing previo a una reunión: evento + correos relacionados → síntesis IA.

    Requiere autenticación JWT + Google OAuth conectado.
    Devuelve 404 si el evento no existe en el calendario del usuario.
    Devuelve 502 si el LLM falla.
    """
    try:
        result = await generate_brief(
            event_id=event_id,
            user=current_user,
            access_token=access_token,
            llm=llm,
            db=db,
        )
    except EventNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Error generando el briefing: {exc}",
        )

    return BriefResponse(
        content=result.content,
        generated_at=result.generated_at,
        event_id=result.event_id,
        event_title=result.event_title,
        project_id=result.project_id,
        project_name=result.project_name,
        sources=result.sources,
    )
