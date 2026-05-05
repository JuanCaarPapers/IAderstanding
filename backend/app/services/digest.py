"""Servicio de Digest diario.

Flujo:
  GmailConnector (últimas 24h, máx 50) + CalendarConnector (hoy)
    → contexto de texto plano (sin bodies, sin tokens)
    → LLMProvider.synthesize()
    → AuditLog (siempre, incluso en error)
    → DigestResult
"""
from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import AuditLog, User, utcnow
from app.integrations.calendar import CalendarConnector, CalendarConnectorError, CalendarEvent
from app.integrations.gmail import EmailMetadata, GmailConnector, GmailConnectorError
from app.prompts.digest import DIGEST_SYSTEM_PROMPT
from app.providers.base import LLMProvider
from app.schemas import Source

logger = logging.getLogger(__name__)


@dataclass
class DigestResult:
    content: str
    generated_at: datetime = field(default_factory=utcnow)
    sources: list[Source] = field(default_factory=list)


# ---------------------------------------------------------------------------
# Formatters — solo metadatos, NUNCA el body del correo
# ---------------------------------------------------------------------------


def _format_emails(emails: list[EmailMetadata]) -> str:
    if not emails:
        return "No hay correos sin leer en las últimas 24 horas."
    lines = [f"({len(emails)} correos sin leer en las últimas 24h):"]
    for e in emails:
        snippet = e.snippet[:200] if e.snippet else ""
        lines.append(
            f"  • [{e.date.strftime('%H:%M')}] De: {e.from_} | Asunto: {e.subject} | {snippet}"
        )
    return "\n".join(lines)


def _format_events(events: list[CalendarEvent]) -> str:
    if not events:
        return "Sin reuniones hoy."
    lines = [f"({len(events)} eventos hoy):"]
    for e in events:
        attendees_str = ", ".join(e.attendees[:5]) if e.attendees else "solo yo"
        lines.append(
            f"  • {e.start.strftime('%H:%M')}–{e.end.strftime('%H:%M')} | {e.title} "
            f"| Asistentes: {attendees_str}"
        )
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Servicio principal
# ---------------------------------------------------------------------------


async def generate_digest(
    user: User,
    access_token: str,
    llm: LLMProvider,
    db: AsyncSession,
) -> DigestResult:
    """Genera el digest diario del ejecutivo.

    El access_token se usa SOLO para inicializar los conectores.
    NUNCA entra en el contexto que se envía al LLM.
    """
    sources: list[Source] = []
    emails: list[EmailMetadata] = []
    events: list[CalendarEvent] = []

    # --- Fetch Gmail (fallo parcial tolerado) ---
    try:
        gmail = GmailConnector(access_token)
        emails = await gmail.get_unread_emails(hours=24, limit=50)
        for e in emails:
            sources.append(Source(type="email", id=e.id, label=e.subject))
    except GmailConnectorError as exc:
        logger.warning("Gmail error en digest [user=%s]: %s", user.id, exc)

    # --- Fetch Calendar (fallo parcial tolerado) ---
    try:
        cal = CalendarConnector(access_token)
        events = await cal.get_todays_events()
        for e in events:
            sources.append(Source(type="event", id=e.id, label=e.title, url=e.html_link))
    except CalendarConnectorError as exc:
        logger.warning("Calendar error en digest [user=%s]: %s", user.id, exc)

    # --- Construir contexto (access_token NUNCA aparece aquí) ---
    today = utcnow().strftime("%A, %d de %B de %Y")
    context = (
        f"FECHA: {today}\n\n"
        f"CORREOS SIN LEER:\n{_format_emails(emails)}\n\n"
        f"REUNIONES DE HOY:\n{_format_events(events)}"
    )

    # --- Llamar al LLM ---
    try:
        response = await llm.synthesize(DIGEST_SYSTEM_PROMPT, context)
    except Exception as exc:
        await _write_audit(db=db, user=user, sources=sources, error=str(exc))
        raise

    await _write_audit(
        db=db,
        user=user,
        sources=sources,
        tokens_input=response.tokens_input,
        tokens_output=response.tokens_output,
        tokens_cached=response.tokens_cached,
    )

    return DigestResult(content=response.content, generated_at=utcnow(), sources=sources)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


async def _write_audit(
    db: AsyncSession,
    user: User,
    sources: list[Source],
    tokens_input: int = 0,
    tokens_output: int = 0,
    tokens_cached: int = 0,
    error: str | None = None,
) -> None:
    log = AuditLog(
        user_id=user.id,
        module="digest",
        sources=[s.model_dump() for s in sources],
        tokens_input=tokens_input,
        tokens_output=tokens_output,
        tokens_cached=tokens_cached,
        error=error,
    )
    db.add(log)
    await db.commit()
