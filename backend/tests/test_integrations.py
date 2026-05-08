"""Tests para GmailConnector y CalendarConnector."""

from datetime import datetime, timezone
from unittest.mock import MagicMock, patch

import pytest

from app.integrations.calendar import CalendarConnector, CalendarConnectorError, CalendarEvent
from app.integrations.drive import DriveConnector, DriveConnectorError, DriveDocMetadata
from app.integrations.gmail import EmailMetadata, GmailConnector, GmailConnectorError


class TestGmailConnector:
    """GmailConnector.get_unread_emails() end-to-end (mocked API)."""

    async def test_get_unread_emails_returns_email_metadata_list(self):
        """Verifica que get_unread_emails retorna list[EmailMetadata]."""
        mock_service = MagicMock()

        # Mock respuesta de Gmail API (list_user_messages)
        mock_service.users().messages().list.return_value.execute.return_value = {
            "messages": [{"id": "123", "threadId": "t1"}]
        }

        # Mock respuesta de get_message
        mock_service.users().messages().get.return_value.execute.return_value = {
            "id": "123",
            "threadId": "t1",
            "payload": {
                "headers": [
                    {"name": "From", "value": "sender@example.com"},
                    {"name": "Subject", "value": "Test Email"},
                    {"name": "Date", "value": "Sat, 4 May 2026 10:00:00 +0000"},
                ]
            },
            "snippet": "Test snippet",
        }

        with patch("app.integrations.gmail.build", return_value=mock_service):
            connector = GmailConnector(access_token="test_token")
            result = await connector.get_unread_emails(hours=24, limit=10)

        assert isinstance(result, list)
        assert len(result) == 1
        assert isinstance(result[0], EmailMetadata)
        assert result[0].from_ == "sender@example.com"
        assert result[0].subject == "Test Email"
        assert result[0].snippet == "Test snippet"

    async def test_get_unread_emails_handles_missing_headers(self):
        """Verifica que maneja headers missing gracefully."""
        mock_service = MagicMock()
        mock_service.users().messages().list.return_value.execute.return_value = {
            "messages": [{"id": "123", "threadId": "t1"}]
        }
        mock_service.users().messages().get.return_value.execute.return_value = {
            "id": "123",
            "threadId": "t1",
            "payload": {"headers": []},
            "snippet": "No headers email",
        }

        with patch("app.integrations.gmail.build", return_value=mock_service):
            connector = GmailConnector(access_token="test_token")
            result = await connector.get_unread_emails(hours=24, limit=10)

        assert len(result) == 1
        assert result[0].from_ == ""
        assert result[0].subject == "(sin asunto)"

    async def test_get_emails_by_keywords_filters_correctly(self):
        """Verifica que get_emails_by_keywords busca por keywords."""
        mock_service = MagicMock()
        mock_service.users().messages().list.return_value.execute.return_value = {
            "messages": [{"id": "456", "threadId": "t2"}]
        }
        mock_service.users().messages().get.return_value.execute.return_value = {
            "id": "456",
            "threadId": "t2",
            "payload": {
                "headers": [
                    {"name": "From", "value": "filter@example.com"},
                    {"name": "Subject", "value": "Important"},
                ]
            },
            "snippet": "Filter test",
        }

        with patch("app.integrations.gmail.build", return_value=mock_service):
            connector = GmailConnector(access_token="test_token")
            result = await connector.get_emails_by_keywords(
                keywords=["important"], days=7, limit=5
            )

        assert len(result) == 1
        assert isinstance(result[0], EmailMetadata)


class TestCalendarConnector:
    """CalendarConnector.get_todays_events() end-to-end (mocked API)."""

    async def test_get_todays_events_returns_event_list(self):
        """Verifica que get_todays_events retorna list[CalendarEvent] con evento."""
        mock_service = MagicMock()

        # Mock respuesta de Calendar API
        mock_service.events().list.return_value.execute.return_value = {
            "items": [
                {
                    "id": "evt1",
                    "summary": "Team Standup",
                    "start": {"dateTime": "2026-05-04T10:00:00Z"},
                    "end": {"dateTime": "2026-05-04T10:30:00Z"},
                    "attendees": [
                        {"email": "alice@example.com", "displayName": "Alice"}
                    ],
                    "description": "Daily sync",
                    "htmlLink": "https://calendar.google.com/...",
                }
            ]
        }

        with patch("app.integrations.calendar.build", return_value=mock_service):
            connector = CalendarConnector(access_token="test_token")
            result = await connector.get_todays_events()

        assert isinstance(result, list)
        assert len(result) == 1
        assert isinstance(result[0], CalendarEvent)
        assert result[0].title == "Team Standup"
        assert len(result[0].attendees) == 1

    async def test_get_events_range_filters_by_time(self):
        """Verifica que get_events_range filtrea por rango de días."""
        mock_service = MagicMock()
        mock_service.events().list.return_value.execute.return_value = {"items": []}

        with patch("app.integrations.calendar.build", return_value=mock_service):
            connector = CalendarConnector(access_token="test_token")
            result = await connector.get_events_range(days=7)

        # Verifica que timeMin y timeMax se pasaron a la API
        call_kwargs = mock_service.events().list.call_args[1]
        assert "timeMin" in call_kwargs
        assert "timeMax" in call_kwargs
        assert result == []

    async def test_calendar_api_error_raises_calendar_error(self):
        """Verifica que API errors se propagan como CalendarConnectorError."""
        mock_service = MagicMock()
        mock_service.events().list.return_value.execute.side_effect = Exception(
            "API Error"
        )

        with patch("app.integrations.calendar.build", return_value=mock_service):
            connector = CalendarConnector(access_token="test_token")

            with pytest.raises(CalendarConnectorError):
                await connector.get_todays_events()


class TestDriveConnector:
    """DriveConnector.search_docs_by_keywords() end-to-end (mocked API)."""

    async def test_search_docs_by_keywords_returns_metadata_only(self):
        mock_service = MagicMock()
        mock_service.files().list.return_value.execute.return_value = {
            "files": [
                {
                    "id": "doc123",
                    "name": "Alpha Roadmap",
                    "webViewLink": "https://drive.google.com/doc123",
                    "mimeType": "application/vnd.google-apps.document",
                    "modifiedTime": "2026-05-04T10:00:00.000Z",
                }
            ]
        }

        with patch("app.integrations.drive.build", return_value=mock_service):
            connector = DriveConnector(access_token="test_token")
            result = await connector.search_docs_by_keywords(["Alpha"], limit=5)

        assert len(result) == 1
        assert isinstance(result[0], DriveDocMetadata)
        assert result[0].id == "doc123"
        assert result[0].name == "Alpha Roadmap"

        call_kwargs = mock_service.files().list.call_args.kwargs
        assert call_kwargs["pageSize"] == 5
        assert call_kwargs["fields"] == "files(id,name,webViewLink,mimeType,modifiedTime)"

    async def test_search_docs_by_keywords_limits_results(self):
        mock_service = MagicMock()
        mock_service.files().list.return_value.execute.return_value = {
            "files": [
                {"id": f"doc{i}", "name": f"Doc {i}"}
                for i in range(10)
            ]
        }

        with patch("app.integrations.drive.build", return_value=mock_service):
            connector = DriveConnector(access_token="test_token")
            result = await connector.search_docs_by_keywords(["Alpha"], limit=5)

        assert len(result) == 5

    async def test_drive_api_error_raises_drive_error(self):
        mock_service = MagicMock()
        mock_service.files().list.return_value.execute.side_effect = Exception(
            "API Error"
        )

        with patch("app.integrations.drive.build", return_value=mock_service):
            connector = DriveConnector(access_token="test_token")

            with pytest.raises(DriveConnectorError):
                await connector.search_docs_by_keywords(["Alpha"], limit=5)
