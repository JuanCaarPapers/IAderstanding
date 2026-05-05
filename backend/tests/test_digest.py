"""Tests para el servicio de Digest diario.

Todos los tests están mockeados — ninguno hace llamadas reales a APIs externas.
asyncio_mode = auto (pytest.ini), no hace falta @pytest.mark.asyncio.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock, call, patch

import pytest

from app.db.models import AuditLog, User
from app.integrations.calendar import CalendarConnectorError, CalendarEvent
from app.integrations.gmail import EmailMetadata, GmailConnectorError
from app.providers.base import LLMResponse
from app.services.digest import DigestResult, _format_emails, _format_events, generate_digest


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _make_user() -> User:
    user = MagicMock(spec=User)
    user.id = uuid.uuid4()
    return user


def _make_db() -> AsyncMock:
    db = AsyncMock()
    db.add = MagicMock()  # session.add() is synchronous in SQLAlchemy
    return db


def _make_llm(content: str = "digest content") -> AsyncMock:
    llm = AsyncMock()
    llm.synthesize = AsyncMock(
        return_value=LLMResponse(
            content=content,
            model="claude-sonnet-4-20250514",
            tokens_input=100,
            tokens_output=50,
            tokens_cached=30,
        )
    )
    return llm


def _make_email(
    id: str = "email-1",
    subject: str = "Test Subject",
    from_: str = "sender@example.com",
    snippet: str = "This is a snippet",
) -> EmailMetadata:
    return EmailMetadata(
        id=id,
        thread_id=f"thread-{id}",
        from_=from_,
        subject=subject,
        date=datetime(2024, 1, 15, 10, 0, tzinfo=timezone.utc),
        snippet=snippet,
    )


def _make_event(
    id: str = "event-1",
    title: str = "Team Sync",
    attendees: list[str] | None = None,
) -> CalendarEvent:
    return CalendarEvent(
        id=id,
        title=title,
        description="Meeting description",
        start=datetime(2024, 1, 15, 9, 0, tzinfo=timezone.utc),
        end=datetime(2024, 1, 15, 10, 0, tzinfo=timezone.utc),
        attendees=attendees if attendees is not None else ["alice@example.com", "bob@example.com"],
        html_link="https://calendar.google.com/event/1",
    )


# ---------------------------------------------------------------------------
# _format_emails
# ---------------------------------------------------------------------------


class TestFormatEmails:
    def test_empty_returns_no_emails_message(self):
        result = _format_emails([])
        assert "No hay correos" in result

    def test_includes_subject_and_sender(self):
        emails = [_make_email(subject="Quarterly Review", from_="cfo@corp.com")]
        result = _format_emails(emails)
        assert "Quarterly Review" in result
        assert "cfo@corp.com" in result

    def test_shows_email_count(self):
        emails = [_make_email(id=f"e{i}") for i in range(3)]
        result = _format_emails(emails)
        assert "3 correos" in result

    def test_snippet_truncated_to_200_chars(self):
        long_snippet = "a" * 300
        emails = [_make_email(snippet=long_snippet)]
        result = _format_emails(emails)
        # The snippet in the output must not exceed 200 chars
        assert "a" * 201 not in result

    def test_multiple_emails_all_appear(self):
        emails = [
            _make_email(id="e1", subject="First"),
            _make_email(id="e2", subject="Second"),
        ]
        result = _format_emails(emails)
        assert "First" in result
        assert "Second" in result


# ---------------------------------------------------------------------------
# _format_events
# ---------------------------------------------------------------------------


class TestFormatEvents:
    def test_empty_returns_no_events_message(self):
        result = _format_events([])
        assert "Sin reuniones" in result

    def test_includes_event_title(self):
        events = [_make_event(title="Board Meeting")]
        result = _format_events(events)
        assert "Board Meeting" in result

    def test_includes_start_time(self):
        events = [_make_event()]
        result = _format_events(events)
        assert "09:00" in result

    def test_shows_event_count(self):
        events = [_make_event(id=f"ev{i}", title=f"Event {i}") for i in range(4)]
        result = _format_events(events)
        assert "4 eventos" in result

    def test_limits_attendees_display_to_5(self):
        many_attendees = [f"user{i}@corp.com" for i in range(10)]
        events = [_make_event(attendees=many_attendees)]
        result = _format_events(events)
        # user0–user4 displayed; user5+ must not appear
        assert "user0@corp.com" in result
        assert "user5@corp.com" not in result

    def test_no_attendees_shows_solo(self):
        events = [_make_event(attendees=[])]
        result = _format_events(events)
        assert "solo yo" in result


# ---------------------------------------------------------------------------
# generate_digest
# ---------------------------------------------------------------------------


class TestGenerateDigest:
    @pytest.fixture
    def mock_gmail(self):
        with patch("app.services.digest.GmailConnector") as mock_cls:
            instance = AsyncMock()
            mock_cls.return_value = instance
            yield instance

    @pytest.fixture
    def mock_calendar(self):
        with patch("app.services.digest.CalendarConnector") as mock_cls:
            instance = AsyncMock()
            mock_cls.return_value = instance
            yield instance

    async def test_success_returns_digest_result(self, mock_gmail, mock_calendar):
        mock_gmail.get_unread_emails = AsyncMock(return_value=[_make_email()])
        mock_calendar.get_todays_events = AsyncMock(return_value=[_make_event()])

        result = await generate_digest(
            user=_make_user(),
            access_token="fake-token",
            llm=_make_llm("Mi digest del día"),
            db=_make_db(),
        )

        assert isinstance(result, DigestResult)
        assert result.content == "Mi digest del día"
        assert result.generated_at is not None
        # 1 email source + 1 event source
        assert len(result.sources) == 2

    async def test_sources_types_correct(self, mock_gmail, mock_calendar):
        mock_gmail.get_unread_emails = AsyncMock(return_value=[_make_email(id="e1")])
        mock_calendar.get_todays_events = AsyncMock(return_value=[_make_event(id="ev1")])

        result = await generate_digest(
            user=_make_user(),
            access_token="token",
            llm=_make_llm(),
            db=_make_db(),
        )

        types = {s.type for s in result.sources}
        assert "email" in types
        assert "event" in types

    async def test_gmail_error_is_tolerated(self, mock_gmail, mock_calendar):
        mock_gmail.get_unread_emails = AsyncMock(
            side_effect=GmailConnectorError("Gmail down")
        )
        mock_calendar.get_todays_events = AsyncMock(return_value=[_make_event()])

        result = await generate_digest(
            user=_make_user(),
            access_token="fake-token",
            llm=_make_llm(),
            db=_make_db(),
        )

        assert isinstance(result, DigestResult)
        # Only event source — no email sources
        assert all(s.type == "event" for s in result.sources)

    async def test_calendar_error_is_tolerated(self, mock_gmail, mock_calendar):
        mock_gmail.get_unread_emails = AsyncMock(return_value=[_make_email()])
        mock_calendar.get_todays_events = AsyncMock(
            side_effect=CalendarConnectorError("Calendar down")
        )

        result = await generate_digest(
            user=_make_user(),
            access_token="fake-token",
            llm=_make_llm(),
            db=_make_db(),
        )

        assert isinstance(result, DigestResult)
        assert all(s.type == "email" for s in result.sources)

    async def test_llm_error_writes_audit_and_raises(self, mock_gmail, mock_calendar):
        mock_gmail.get_unread_emails = AsyncMock(return_value=[])
        mock_calendar.get_todays_events = AsyncMock(return_value=[])

        llm = AsyncMock()
        llm.synthesize = AsyncMock(side_effect=RuntimeError("LLM unavailable"))
        db = _make_db()

        with pytest.raises(RuntimeError, match="LLM unavailable"):
            await generate_digest(
                user=_make_user(),
                access_token="fake-token",
                llm=llm,
                db=db,
            )

        db.add.assert_called_once()
        db.commit.assert_called_once()
        logged: AuditLog = db.add.call_args[0][0]
        assert logged.error == "LLM unavailable"

    async def test_audit_written_on_success(self, mock_gmail, mock_calendar):
        mock_gmail.get_unread_emails = AsyncMock(return_value=[_make_email()])
        mock_calendar.get_todays_events = AsyncMock(return_value=[])
        db = _make_db()

        await generate_digest(
            user=_make_user(),
            access_token="fake-token",
            llm=_make_llm(),
            db=db,
        )

        db.add.assert_called_once()
        db.commit.assert_called_once()
        logged: AuditLog = db.add.call_args[0][0]
        assert logged.tokens_input == 100
        assert logged.tokens_output == 50
        assert logged.tokens_cached == 30
        assert logged.error is None
        assert logged.module == "digest"

    async def test_access_token_never_in_llm_context(self, mock_gmail, mock_calendar):
        mock_gmail.get_unread_emails = AsyncMock(return_value=[])
        mock_calendar.get_todays_events = AsyncMock(return_value=[])

        secret_token = "super-secret-oauth-access-token"
        llm = _make_llm()

        await generate_digest(
            user=_make_user(),
            access_token=secret_token,
            llm=llm,
            db=_make_db(),
        )

        # synthesize(system_prompt, user_content) — check both args
        args = llm.synthesize.call_args[0]
        system_prompt = args[0]
        user_content = args[1]
        assert secret_token not in system_prompt
        assert secret_token not in user_content

    async def test_uses_gmail_connector_with_correct_params(self, mock_gmail, mock_calendar):
        mock_gmail.get_unread_emails = AsyncMock(return_value=[])
        mock_calendar.get_todays_events = AsyncMock(return_value=[])

        await generate_digest(
            user=_make_user(),
            access_token="tok",
            llm=_make_llm(),
            db=_make_db(),
        )

        mock_gmail.get_unread_emails.assert_called_once_with(hours=24, limit=50)
