"""Modelos Pydantic compartidos entre servicios y rutas."""
from __future__ import annotations

from pydantic import BaseModel


class Source(BaseModel):
    """Referencia a una fuente de datos consultada (correo, evento, doc).

    NUNCA debe contener body, html, payload ni texto completo del correo.
    Solo metadatos: tipo, id, etiqueta y url opcional.
    """

    type: str        # "email" | "event" | "doc"
    id: str
    label: str
    url: str | None = None
