from __future__ import annotations

import logging
from dataclasses import dataclass

from app.db.models import Project
from app.providers.base import LLMProvider, LLMResponse

logger = logging.getLogger(__name__)


@dataclass
class ProjectRouteResult:
    project: Project | None
    llm_response: LLMResponse | None = None


async def route_project(
    text: str,
    projects: list[Project],
    llm: LLMProvider,
) -> ProjectRouteResult:
    """Clasifica texto contra proyectos activos.

    Respuesta exacta requerida. Cualquier fallo o "unknown" cae a sin proyecto.
    """
    if not projects:
        return ProjectRouteResult(project=None)

    by_name = {project.name: project for project in projects}
    try:
        response = await llm.classify(text, list(by_name))
    except Exception as exc:
        logger.warning("Project routing error: %s", exc)
        return ProjectRouteResult(project=None)

    if not isinstance(response.content, str):
        return ProjectRouteResult(project=None)

    candidate = response.content.strip()
    if candidate == "unknown":
        return ProjectRouteResult(project=None, llm_response=response)

    return ProjectRouteResult(
        project=by_name.get(candidate),
        llm_response=response,
    )
