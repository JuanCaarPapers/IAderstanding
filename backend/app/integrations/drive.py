from __future__ import annotations

from datetime import datetime, timezone

from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from pydantic import BaseModel


class DriveDocMetadata(BaseModel):
    id: str
    name: str
    web_view_link: str | None = None
    mime_type: str | None = None
    modified_time: datetime | None = None


class DriveConnectorError(Exception):
    pass


class DriveConnector:
    TIMEOUT_SECONDS = 2

    def __init__(self, access_token: str):
        creds = Credentials(token=access_token)
        self._service = build("drive", "v3", credentials=creds, cache_discovery=False)

    def _parse_doc(self, item: dict) -> DriveDocMetadata:
        modified_time = None
        if item.get("modifiedTime"):
            modified_time = datetime.fromisoformat(
                item["modifiedTime"].replace("Z", "+00:00")
            ).astimezone(timezone.utc)

        return DriveDocMetadata(
            id=item["id"],
            name=item.get("name", "(sin título)"),
            web_view_link=item.get("webViewLink"),
            mime_type=item.get("mimeType"),
            modified_time=modified_time,
        )

    def _build_query(self, keywords: list[str]) -> str:
        clauses = ["trashed = false"]
        clean_keywords = [kw.strip() for kw in keywords if kw.strip()]
        if clean_keywords:
            keyword_clauses = []
            for kw in clean_keywords[:10]:
                escaped = kw.replace("\\", "\\\\").replace("'", "\\'")
                keyword_clauses.append(f"name contains '{escaped}'")
                keyword_clauses.append(f"fullText contains '{escaped}'")
            clauses.append("(" + " or ".join(keyword_clauses) + ")")
        return " and ".join(clauses)

    async def search_docs_by_keywords(
        self,
        keywords: list[str],
        limit: int = 5,
    ) -> list[DriveDocMetadata]:
        """Busca documentos de Drive por metadata/contenido indexado.

        Devuelve solo metadata. Nunca descarga ni persiste cuerpos de documentos.
        """
        try:
            response = (
                self._service.files()
                .list(
                    q=self._build_query(keywords),
                    pageSize=limit,
                    fields="files(id,name,webViewLink,mimeType,modifiedTime)",
                    orderBy="modifiedTime desc",
                    supportsAllDrives=True,
                    includeItemsFromAllDrives=True,
                )
                .execute()
            )
            return [self._parse_doc(item) for item in response.get("files", [])[:limit]]
        except Exception as exc:
            raise DriveConnectorError(f"Drive API error: {exc}") from exc
