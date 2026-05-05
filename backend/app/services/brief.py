"""Servicio de Meeting Brief.

Flujo:
  CalendarConnector.get_event_by_id(event_id)
    → resolver keywords del evento (título + proyectos del usuario)
    → GmailConnector.get_emails_by_keywords() — últimos 14 días, máx 50
    → contexto de texto plano (sin bodies, sin tokens)
    → LLMProvider.synthesize()
    → AuditLog (siempre, incluso en error)
    → BriefResult
"""
from __future__ import annotations

import logging
import re
import uuid
from dataclasses import dataclass, field

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import AuditLog, Project, User, utcnow
from app.integrations.calendar import CalendarConnector, CalendarConnectorError, CalendarEvent
from app.integrations.drive import DriveConnector, DriveConnectorError, DriveDocMetadata
from app.integrations.gmail import EmailMetadata, GmailConnector, GmailConnectorError
from app.prompts.brief import BRIEF_SYSTEM_PROMPT
from app.providers.base import LLMProvider
from app.schemas import Source
from app.services.project_router import route_project

logger = logging.getLogger(__name__)


class EventNotFoundError(Exception):
    pass


@dataclass
class BriefResult:
    content: str
    event_id: str
    event_title: str
    generated_at: datetime = field(default_factory=utcnow)
    project_id: str | None = None
    project_name: str | None = None
    sources: list[Source] = field(default_factory=list)


# ---------------------------------------------------------------------------
# Keyword resolution
# ---------------------------------------------------------------------------


def _words_from_title(title: str) -> list[str]:
    """Extrae palabras significativas del título del evento (≥4 chars)."""
    stop_words = {
        "meeting", "reunión", "call", "sync", "review", "con", "with",
        "and", "the", "una", "los", "las", "para", "sobre",
    }
    words = re.findall(r"[A-Za-záéíóúñÁÉÍÓÚÑ]{4,}", title)
    return [w for w in words if w.lower() not in stop_words]


def _resolve_keywords(event: CalendarEvent, projects: list[Project]) -> list[str]:
    """Combina keywords del evento y de proyectos relacionados.

    Busca proyectos cuyos keywords/participantes aparecen en el título del evento.
    Limita a 10 keywords para no saturar la query de Gmail.
    """
    title_lower = event.title.lower()
    keywords: list[str] = []

    # Keywords de proyectos que coinciden con el título
    for project in projects:
        project_keywords: list[str] = project.keywords or []
        project_participants: list[str] = project.participants or []
        match = any(kw.lower() in title_lower for kw in project_keywords + project_participants)
        if match:
            keywords.extend(project_keywords)

    # Fallback: palabras del propio título
    if not keywords:
        keywords = _words_from_title(event.title)

    # Deduplicar y limitar
    seen: set[str] = set()
    result: list[str] = []
    for kw in keywords:
        if kw not in seen:
            seen.add(kw)
            result.append(kw)
        if len(result) >= 10:
            break

    return result


# ---------------------------------------------------------------------------
# Formatters — solo metadatos, NUNCA el body del correo
# ---------------------------------------------------------------------------


def _format_event(event: CalendarEvent) -> str:
    attendees_str = ", ".join(event.attendees) if event.attendees else "solo yo"
    desc = event.description[:300] if event.description else "(sin descripción)"
    return (
        f"Título: {event.title}\n"
        f"Inicio: {event.start.strftime('%A %d de %B, %H:%M')} UTC\n"
        f"Fin: {event.end.strftime('%H:%M')} UTC\n"
        f"Asistentes: {attendees_str}\n"
        f"Descripción: {desc}"
    )


def _format_emails(emails: list[EmailMetadata]) -> str:
    if not emails:
        return "No se encontraron correos relacionados."
    lines = [f"({len(emails)} correos relacionados, últimos 14 días):"]
    for e in emails:
        snippet = e.snippet[:200] if e.snippet else ""
        lines.append(
            f"  • [{e.date.strftime('%Y-%m-%d %H:%M')}] De: {e.from_} | "
            f"Asunto: {e.subject} | {snippet}"
        )
    return "\n".join(lines)


def _format_docs(docs: list[DriveDocMetadata]) -> str:
    if not docs:
        return "No se encontraron documentos relacionados."
    lines = [f"({len(docs)} documentos relacionados):"]
    for d in docs:
        modified = d.modified_time.strftime("%Y-%m-%d") if d.modified_time else "fecha desconocida"
        lines.append(f"  • [{modified}] {d.name}")
    return "\n".join(lines)


def _safe_project_id(project: Project | None) -> str | None:
    if project is None:
        return None
    value = getattr(project, "id", None)
    if value is None:
        return None
    try:
        return str(uuid.UUID(str(value)))
    except (TypeError, ValueError, AttributeError):
        return None


# ---------------------------------------------------------------------------
# Servicio principal
# ---------------------------------------------------------------------------


async def generate_brief(
    event_id: str,
    user: User,
    access_token: str,
    llm: LLMProvider,
    db: AsyncSession,
) -> BriefResult:
    """Genera el briefing previo a una reunión.

    El access_token se usa SOLO para inicializar los conectores.
    NUNCA entra en el contexto que se envía al LLM.
    """
    sources: list[Source] = []

    # --- Fetch evento ---
    try:
        cal = CalendarConnector(access_token)
        event = await cal.get_event_by_id(event_id)
    except CalendarConnectorError as exc:
        await _write_audit(db=db, user=user, sources=[], error=str(exc))
        raise

    if not event:
        await _write_audit(
            db=db, user=user, sources=[],
            error=f"Event {event_id!r} not found",
        )
        raise EventNotFoundError(f"Evento '{event_id}' no encontrado en el calendario")

    sources.append(Source(type="event", id=event.id, label=event.title, url=event.html_link))

    # --- Resolver keywords ---
    result = await db.execute(
        select(Project).where(
            Project.user_id == user.id,
            Project.is_active == True,  # noqa: E712
        )
    )
    projects = list(result.scalars().all())
    routing = await route_project(
        text=f"{event.title}\n{event.description or ''}",
        projects=projects,
        llm=llm,
    )
    project = routing.project
    routing_tokens_input = routing.llm_response.tokens_input if routing.llm_response else 0
    routing_tokens_output = routing.llm_response.tokens_output if routing.llm_response else 0
    routing_tokens_cached = routing.llm_response.tokens_cached if routing.llm_response else 0

    if project:
        keywords = [project.name] + list(project.keywords or [])
    else:
        keywords = _resolve_keywords(event, projects)

    # --- Fetch correos relacionados (fallo parcial tolerado) ---
    emails: list[EmailMetadata] = []
    if keywords:
        try:
            gmail = GmailConnector(access_token)
            emails = await gmail.get_emails_by_keywords(keywords, days=14, limit=50)
            for e in emails:
                sources.append(Source(type="email", id=e.id, label=e.subject))
        except GmailConnectorError as exc:
            logger.warning("Gmail error en brief [user=%s, event=%s]: %s", user.id, event_id, exc)

    # --- Fetch documentos relacionados (fallo parcial tolerado) ---
    docs: list[DriveDocMetadata] = []
    if keywords:
        try:
            drive = DriveConnector(access_token)
            docs = await drive.search_docs_by_keywords(keywords, limit=5)
            for d in docs:
                sources.append(Source(type="doc", id=d.id, label=d.name, url=d.web_view_link))
        except DriveConnectorError as exc:
            logger.warning("Drive error en brief [user=%s, event=%s]: %s", user.id, event_id, exc)

    # --- Construir contexto (access_token NUNCA aparece aquí) ---
    project_context = (
        f"PROYECTO IDENTIFICADO: {project.name}"
        if project
        else "PROYECTO IDENTIFICADO: unknown"
    )
    context = (
        f"{project_context}\n\n"
        f"REUNIÓN:\n{_format_event(event)}\n\n"
        f"CORREOS RELACIONADOS:\n{_format_emails(emails)}\n\n"
        f"DOCUMENTOS RELACIONADOS:\n{_format_docs(docs)}"
    )

    # --- Llamar al LLM ---
    try:
        response = await llm.synthesize(BRIEF_SYSTEM_PROMPT, context)
    except Exception as exc:
        await _write_audit(
            db=db,
            user=user,
            sources=sources,
            tokens_input=routing_tokens_input,
            tokens_output=routing_tokens_output,
            tokens_cached=routing_tokens_cached,
            error=str(exc),
        )
        raise

    await _write_audit(
        db=db,
        user=user,
        sources=sources,
        tokens_input=routing_tokens_input + response.tokens_input,
        tokens_output=routing_tokens_output + response.tokens_output,
        tokens_cached=routing_tokens_cached + response.tokens_cached,
    )

    return BriefResult(
        content=response.content,
        generated_at=utcnow(),
        event_id=event.id,
        event_title=event.title,
        project_id=_safe_project_id(project),
        project_name=project.name if project else None,
        sources=sources,
    )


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
        module="brief",
        sources=[s.model_dump() for s in sources],
        tokens_input=tokens_input,
        tokens_output=tokens_output,
        tokens_cached=tokens_cached,
        error=error,
    )
    db.add(log)
    await db.commit()
