from datetime import datetime, timezone
from zoneinfo import ZoneInfo

import httpx
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from pydantic import BaseModel


class EmailMetadata(BaseModel):
    id: str
    thread_id: str
    from_: str
    subject: str
    date: datetime
    snippet: str  # ≤ 200 chars — NUNCA el body completo


class GmailConnectorError(Exception):
    pass


class GmailConnector:
    TIMEOUT_SECONDS = 3

    def __init__(self, access_token: str):
        creds = Credentials(token=access_token)
        self._service = build("gmail", "v1", credentials=creds, cache_discovery=False)

    def _parse_headers(self, headers: list[dict]) -> dict:
        return {h["name"].lower(): h["value"] for h in headers}

    def _parse_email(self, msg: dict) -> EmailMetadata:
        headers = self._parse_headers(msg.get("payload", {}).get("headers", []))
        date_str = headers.get("date", "")
        try:
            from email.utils import parsedate_to_datetime
            date = parsedate_to_datetime(date_str).astimezone(timezone.utc)
        except Exception:
            date = datetime.now(timezone.utc)

        snippet = msg.get("snippet", "")[:200]
        return EmailMetadata(
            id=msg["id"],
            thread_id=msg.get("threadId", ""),
            from_=headers.get("from", ""),
            subject=headers.get("subject", "(sin asunto)"),
            date=date,
            snippet=snippet,
        )

    def _fetch_message_metadata(self, msg_id: str) -> dict:
        # format="metadata" garantiza que nunca se descarga el body del correo
        return (
            self._service.users()
            .messages()
            .get(userId="me", id=msg_id, format="metadata", metadataHeaders=["From", "Subject", "Date"])
            .execute()
        )

    async def get_unread_emails(self, hours: int = 24, limit: int = 50) -> list[EmailMetadata]:
        try:
            query = f"is:unread newer_than:{hours}h"
            response = self._service.users().messages().list(
                userId="me", q=query, maxResults=limit
            ).execute()
            messages = response.get("messages", [])

            results = []
            for msg_ref in messages[:limit]:
                msg = self._fetch_message_metadata(msg_ref["id"])
                results.append(self._parse_email(msg))
            return results
        except Exception as exc:
            raise GmailConnectorError(f"Gmail API error: {exc}") from exc

    async def get_emails_by_keywords(
        self, keywords: list[str], days: int = 14, limit: int = 50
    ) -> list[EmailMetadata]:
        try:
            keyword_query = " OR ".join(keywords)
            query = f"({keyword_query}) newer_than:{days}d"
            response = self._service.users().messages().list(
                userId="me", q=query, maxResults=limit
            ).execute()
            messages = response.get("messages", [])

            results = []
            for msg_ref in messages[:limit]:
                msg = self._fetch_message_metadata(msg_ref["id"])
                results.append(self._parse_email(msg))
            return results
        except Exception as exc:
            raise GmailConnectorError(f"Gmail API error: {exc}") from exc
