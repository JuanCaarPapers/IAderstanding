"""Endpoint GET /api/audit — trazabilidad de fuentes por usuario."""
from __future__ import annotations

from datetime import datetime
from typing import Any, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_user
from app.db.models import AuditLog, User
from app.db.session import get_db

router = APIRouter(prefix="/api/audit", tags=["audit"])


class AuditLogResponse(BaseModel):
    id: UUID
    module: str
    sources: Optional[list[Any]]
    tokens_input: int
    tokens_output: int
    tokens_cached: int
    error: Optional[str]
    created_at: datetime


@router.get("", response_model=list[AuditLogResponse])
async def get_audit_logs(
    module: Optional[str] = Query(None, description="Filtrar por módulo: digest, brief"),
    limit: int = Query(20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[AuditLogResponse]:
    """Devuelve los últimos N registros de auditoría del usuario.

    Solo metadatos — nunca contenido de correos.
    """
    stmt = (
        select(AuditLog)
        .where(AuditLog.user_id == current_user.id)
        .order_by(AuditLog.created_at.desc())
        .limit(limit)
    )
    if module:
        stmt = stmt.where(AuditLog.module == module)

    result = await db.execute(stmt)
    logs = result.scalars().all()

    return [
        AuditLogResponse(
            id=log.id,
            module=log.module,
            sources=log.sources,
            tokens_input=log.tokens_input,
            tokens_output=log.tokens_output,
            tokens_cached=log.tokens_cached,
            error=log.error,
            created_at=log.created_at,
        )
        for log in logs
    ]
