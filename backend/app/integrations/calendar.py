from __future__ import annotations

from datetime import datetime, timedelta, timezone

from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from pydantic import BaseModel


class CalendarEvent(BaseModel):
    id: str
    title: str
    description: str | None
    start: datetime
    end: datetime
    attendees: list[str]  # solo emails
    html_link: str


class CalendarConnectorError(Exception):
    pass


class CalendarConnector:
    TIMEOUT_SECONDS = 3

    def __init__(self, access_token: str):
        creds = Credentials(token=access_token)
        self._service = build("calendar", "v3", credentials=creds, cache_discovery=False)

    def _parse_event(self, event: dict) -> CalendarEvent:
        def parse_dt(dt_field: dict) -> datetime:
            if "dateTime" in dt_field:
                return datetime.fromisoformat(dt_field["dateTime"]).astimezone(timezone.utc)
            # Evento de todo el día
            return datetime.fromisoformat(dt_field["date"]).replace(tzinfo=timezone.utc)

        attendees = [
            a["email"]
            for a in event.get("attendees", [])
            if not a.get("self", False)
        ]
        return CalendarEvent(
            id=event["id"],
            title=event.get("summary", "(sin título)"),
            description=event.get("description"),
            start=parse_dt(event["start"]),
            end=parse_dt(event["end"]),
            attendees=attendees,
            html_link=event.get("htmlLink", ""),
        )

    async def get_todays_events(self) -> list[CalendarEvent]:
        try:
            now = datetime.now(timezone.utc)
            time_min = now.replace(hour=0, minute=0, second=0, microsecond=0).isoformat()
            time_max = now.replace(hour=23, minute=59, second=59, microsecond=0).isoformat()

            response = self._service.events().list(
                calendarId="primary",
                timeMin=time_min,
                timeMax=time_max,
                singleEvents=True,
                orderBy="startTime",
            ).execute()

            return [self._parse_event(e) for e in response.get("items", [])]
        except Exception as exc:
            raise CalendarConnectorError(f"Calendar API error: {exc}") from exc

    async def get_event_by_id(self, event_id: str) -> CalendarEvent | None:
        """Obtiene un evento por su ID. Devuelve None si no existe."""
        try:
            event = (
                self._service.events()
                .get(calendarId="primary", eventId=event_id)
                .execute()
            )
            return self._parse_event(event)
        except Exception as exc:
            error_str = str(exc)
            if "404" in error_str or "notFound" in error_str:
                return None
            raise CalendarConnectorError(f"Calendar API error: {exc}") from exc

    async def get_events_range(self, days: int = 7) -> list[CalendarEvent]:
        try:
            now = datetime.now(timezone.utc)
            time_min = now.isoformat()
            time_max = (now + timedelta(days=days)).isoformat()

            response = self._service.events().list(
                calendarId="primary",
                timeMin=time_min,
                timeMax=time_max,
                singleEvents=True,
                orderBy="startTime",
            ).execute()

            return [self._parse_event(e) for e in response.get("items", [])]
        except Exception as exc:
            raise CalendarConnectorError(f"Calendar API error: {exc}") from exc
