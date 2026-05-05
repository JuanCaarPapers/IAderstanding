"""Tests para el servicio de Meeting Brief.

Todos los tests están mockeados — ninguno hace llamadas reales a APIs externas.
asyncio_mode = auto (pytest.ini), no hace falta @pytest.mark.asyncio.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.db.models import AuditLog, Project, User
from app.integrations.calendar import CalendarConnectorError, CalendarEvent
from app.integrations.drive import DriveConnectorError, DriveDocMetadata
from app.integrations.gmail import EmailMetadata, GmailConnectorError
from app.providers.base import LLMResponse
from app.services.brief import (
    BriefResult,
    EventNotFoundError,
    _format_emails,
    _format_event,
    _resolve_keywords,
    _words_from_title,
    generate_brief,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _make_user() -> User:
    user = MagicMock(spec=User)
    user.id = uuid.uuid4()
    return user


def _make_db(projects: list[Project] | None = None) -> AsyncMock:
    """Crea un AsyncSession mock que devuelve `projects` al ejecutar la query."""
    db = AsyncMock()
    db.add = MagicMock()  # session.add() is synchronous in SQLAlchemy
    scalars_mock = MagicMock()
    scalars_mock.all.return_value = projects or []
    result_mock = MagicMock()
    result_mock.scalars.return_value = scalars_mock
    db.execute = AsyncMock(return_value=result_mock)
    return db


def _make_llm(content: str = "brief content") -> AsyncMock:
    llm = AsyncMock()
    llm.synthesize = AsyncMock(
        return_value=LLMResponse(
            content=content,
            model="claude-sonnet-4-20250514",
            tokens_input=200,
            tokens_output=80,
            tokens_cached=60,
        )
    )
    return llm


def _make_event(
    id: str = "event-42",
    title: str = "Project Alpha Review",
    attendees: list[str] | None = None,
    description: str | None = "Review Q1 progress",
) -> CalendarEvent:
    return CalendarEvent(
        id=id,
        title=title,
        description=description,
        start=datetime(2024, 2, 20, 14, 0, tzinfo=timezone.utc),
        end=datetime(2024, 2, 20, 15, 0, tzinfo=timezone.utc),
        attendees=attendees if attendees is not None else ["alice@corp.com", "bob@corp.com"],
        html_link="https://calendar.google.com/event/42",
    )


def _make_email(
    id: str = "email-1",
    subject: str = "Alpha update",
    from_: str = "pm@corp.com",
    snippet: str = "Here is the latest update on Alpha",
) -> EmailMetadata:
    return EmailMetadata(
        id=id,
        thread_id=f"thread-{id}",
        from_=from_,
        subject=subject,
        date=datetime(2024, 2, 18, 10, 0, tzinfo=timezone.utc),
        snippet=snippet,
    )


def _make_doc(
    id: str = "doc-1",
    name: str = "Alpha plan",
    url: str = "https://drive.google.com/doc/1",
) -> DriveDocMetadata:
    return DriveDocMetadata(
        id=id,
        name=name,
        web_view_link=url,
        mime_type="application/vnd.google-apps.document",
        modified_time=datetime(2024, 2, 19, 10, 0, tzinfo=timezone.utc),
    )


def _make_project(
    name: str = "Alpha",
    keywords: list[str] | None = None,
    participants: list[str] | None = None,
) -> Project:
    project = MagicMock(spec=Project)
    project.id = uuid.uuid4()
    project.name = name
    project.keywords = keywords or ["Alpha", "Q1"]
    project.participants = participants or []
    project.is_active = True
    return project


# ---------------------------------------------------------------------------
# _words_from_title
# ---------------------------------------------------------------------------


class TestWordsFromTitle:
    def test_returns_significant_words(self):
        words = _words_from_title("Project Alpha Review")
        assert "Alpha" in words
        assert "Project" in words
        assert "Review" not in words  # stop word

    def test_filters_short_words(self):
        words = _words_from_title("Fix bug in app")
        # "Fix" (3 chars) and "bug" (3 chars) and "app" (3 chars) should all be filtered
        assert "Fix" not in words
        assert "bug" not in words
        assert "app" not in words

    def test_filters_stop_words(self):
        words = _words_from_title("Meeting with Alice about the sync")
        assert "with" not in words
        assert "sync" not in words  # stop word
        assert "meeting" not in words  # stop word (case insensitive)

    def test_empty_title_returns_empty(self):
        words = _words_from_title("")
        assert words == []

    def test_long_word_is_included(self):
        words = _words_from_title("Infrastructura review")
        assert "Infrastructura" in words

    def test_accented_words_included(self):
        words = _words_from_title("Reunión estratégica")
        # "estratégica" is ≥4 chars and not a stop word
        assert "estratégica" in words


# ---------------------------------------------------------------------------
# _resolve_keywords
# ---------------------------------------------------------------------------


class TestResolveKeywords:
    def test_uses_project_keywords_when_title_matches(self):
        event = _make_event(title="Alpha quarterly review")
        project = _make_project(name="Alpha", keywords=["Alpha", "roadmap", "Q1"])
        keywords = _resolve_keywords(event, [project])
        assert "Alpha" in keywords
        assert "roadmap" in keywords

    def test_fallback_to_title_words_when_no_project_matches(self):
        event = _make_event(title="Unrelated board discussion")
        project = _make_project(name="Beta", keywords=["Beta", "sprint"])
        keywords = _resolve_keywords(event, [project])
        # No project keyword matches "Unrelated board discussion"
        # Should fall back to title words
        assert keywords  # not empty
        # "Unrelated" is 9 chars and not a stop word
        assert "Unrelated" in keywords

    def test_deduplicates_keywords(self):
        event = _make_event(title="Alpha Alpha planning")
        project = _make_project(keywords=["Alpha", "Alpha", "planning"])
        keywords = _resolve_keywords(event, [project])
        assert keywords.count("Alpha") == 1

    def test_limits_to_10_keywords(self):
        event = _make_event(title="Alpha project")
        many_keywords = [f"keyword{i}" for i in range(20)]
        project = _make_project(keywords=many_keywords)
        # Force match so project keywords are used
        project.keywords = ["Alpha"] + many_keywords
        keywords = _resolve_keywords(event, [project])
        assert len(keywords) <= 10

    def test_uses_project_participants_for_matching(self):
        event = _make_event(title="alice presentation")
        project = _make_project(keywords=["roadmap"], participants=["alice"])
        keywords = _resolve_keywords(event, [project])
        assert "roadmap" in keywords

    def test_empty_projects_falls_back_to_title(self):
        event = _make_event(title="Quarterly strategy session")
        keywords = _resolve_keywords(event, [])
        assert keywords  # not empty
        assert "Quarterly" in keywords or "strategy" in keywords or "session" in keywords


# ---------------------------------------------------------------------------
# _format_event
# ---------------------------------------------------------------------------


class TestFormatEvent:
    def test_includes_title(self):
        event = _make_event(title="Budget Planning")
        result = _format_event(event)
        assert "Budget Planning" in result

    def test_includes_attendees(self):
        event = _make_event(attendees=["ceo@corp.com", "cfo@corp.com"])
        result = _format_event(event)
        assert "ceo@corp.com" in result
        assert "cfo@corp.com" in result

    def test_no_attendees_shows_solo(self):
        event = _make_event(attendees=[])
        result = _format_event(event)
        assert "solo yo" in result

    def test_includes_description(self):
        event = _make_event(description="Discuss the Q2 budget")
        result = _format_event(event)
        assert "Discuss the Q2 budget" in result

    def test_no_description_shows_placeholder(self):
        event = _make_event(description=None)
        result = _format_event(event)
        assert "sin descripción" in result

    def test_description_truncated_to_300_chars(self):
        long_desc = "x" * 400
        event = _make_event(description=long_desc)
        result = _format_event(event)
        assert "x" * 301 not in result


# ---------------------------------------------------------------------------
# _format_emails (brief version)
# ---------------------------------------------------------------------------


class TestFormatEmailsBrief:
    def test_empty_returns_no_emails_message(self):
        result = _format_emails([])
        assert "No se encontraron" in result

    def test_includes_subject_and_sender(self):
        emails = [_make_email(subject="Alpha deadline", from_="pm@corp.com")]
        result = _format_emails(emails)
        assert "Alpha deadline" in result
        assert "pm@corp.com" in result

    def test_shows_email_count(self):
        emails = [_make_email(id=f"e{i}") for i in range(5)]
        result = _format_emails(emails)
        assert "5 correos" in result


# ---------------------------------------------------------------------------
# generate_brief
# ---------------------------------------------------------------------------


class TestGenerateBrief:
    @pytest.fixture
    def mock_calendar(self):
        with patch("app.services.brief.CalendarConnector") as mock_cls:
            instance = AsyncMock()
            mock_cls.return_value = instance
            yield instance

    @pytest.fixture
    def mock_gmail(self):
        with patch("app.services.brief.GmailConnector") as mock_cls:
            instance = AsyncMock()
            mock_cls.return_value = instance
            yield instance

    @pytest.fixture(autouse=True)
    def mock_drive(self):
        with patch("app.services.brief.DriveConnector") as mock_cls:
            instance = AsyncMock()
            instance.search_docs_by_keywords = AsyncMock(return_value=[])
            mock_cls.return_value = instance
            yield instance

    async def test_success_returns_brief_result(self, mock_calendar, mock_gmail):
        event = _make_event()
        mock_calendar.get_event_by_id = AsyncMock(return_value=event)
        mock_gmail.get_emails_by_keywords = AsyncMock(return_value=[_make_email()])

        result = await generate_brief(
            event_id="event-42",
            user=_make_user(),
            access_token="fake-token",
            llm=_make_llm("Mi briefing"),
            db=_make_db(),
        )

        assert isinstance(result, BriefResult)
        assert result.content == "Mi briefing"
        assert result.event_id == "event-42"
        assert result.event_title == "Project Alpha Review"
        assert result.generated_at is not None
        # at least the event source
        assert any(s.type == "event" for s in result.sources)

    async def test_event_not_found_raises_event_not_found_error(self, mock_calendar, mock_gmail):
        mock_calendar.get_event_by_id = AsyncMock(return_value=None)
        db = _make_db()

        with pytest.raises(EventNotFoundError):
            await generate_brief(
                event_id="nonexistent",
                user=_make_user(),
                access_token="fake-token",
                llm=_make_llm(),
                db=db,
            )

        # Audit must still be written
        db.add.assert_called_once()
        db.commit.assert_called_once()

    async def test_calendar_error_propagates(self, mock_calendar, mock_gmail):
        mock_calendar.get_event_by_id = AsyncMock(
            side_effect=CalendarConnectorError("Calendar API down")
        )
        db = _make_db()

        with pytest.raises(CalendarConnectorError):
            await generate_brief(
                event_id="event-42",
                user=_make_user(),
                access_token="fake-token",
                llm=_make_llm(),
                db=db,
            )

        # Audit written with error
        db.add.assert_called_once()
        logged: AuditLog = db.add.call_args[0][0]
        assert "Calendar API down" in logged.error

    async def test_gmail_error_is_tolerated(self, mock_calendar, mock_gmail):
        event = _make_event()
        mock_calendar.get_event_by_id = AsyncMock(return_value=event)
        mock_gmail.get_emails_by_keywords = AsyncMock(
            side_effect=GmailConnectorError("Gmail down")
        )

        result = await generate_brief(
            event_id="event-42",
            user=_make_user(),
            access_token="fake-token",
            llm=_make_llm(),
            db=_make_db(),
        )

        assert isinstance(result, BriefResult)
        # Only event source — Gmail failed
        assert all(s.type == "event" for s in result.sources)

    async def test_llm_error_writes_audit_and_raises(self, mock_calendar, mock_gmail):
        event = _make_event()
        mock_calendar.get_event_by_id = AsyncMock(return_value=event)
        mock_gmail.get_emails_by_keywords = AsyncMock(return_value=[])

        llm = AsyncMock()
        llm.synthesize = AsyncMock(side_effect=RuntimeError("LLM down"))
        db = _make_db()

        with pytest.raises(RuntimeError, match="LLM down"):
            await generate_brief(
                event_id="event-42",
                user=_make_user(),
                access_token="fake-token",
                llm=llm,
                db=db,
            )

        db.add.assert_called_once()
        db.commit.assert_called_once()
        logged: AuditLog = db.add.call_args[0][0]
        assert logged.error == "LLM down"

    async def test_audit_written_on_success(self, mock_calendar, mock_gmail):
        event = _make_event()
        mock_calendar.get_event_by_id = AsyncMock(return_value=event)
        mock_gmail.get_emails_by_keywords = AsyncMock(return_value=[_make_email()])
        db = _make_db()

        await generate_brief(
            event_id="event-42",
            user=_make_user(),
            access_token="fake-token",
            llm=_make_llm(),
            db=db,
        )

        db.add.assert_called_once()
        db.commit.assert_called_once()
        logged: AuditLog = db.add.call_args[0][0]
        assert logged.tokens_input == 200
        assert logged.tokens_output == 80
        assert logged.tokens_cached == 60
        assert logged.error is None
        assert logged.module == "brief"

    async def test_access_token_never_in_llm_context(self, mock_calendar, mock_gmail):
        event = _make_event()
        mock_calendar.get_event_by_id = AsyncMock(return_value=event)
        mock_gmail.get_emails_by_keywords = AsyncMock(return_value=[])

        secret_token = "super-secret-oauth-access-token"
        llm = _make_llm()

        await generate_brief(
            event_id="event-42",
            user=_make_user(),
            access_token=secret_token,
            llm=llm,
            db=_make_db(),
        )

        args = llm.synthesize.call_args[0]
        system_prompt = args[0]
        user_content = args[1]
        assert secret_token not in system_prompt
        assert secret_token not in user_content

    async def test_sources_include_email_and_event(self, mock_calendar, mock_gmail):
        event = _make_event(id="ev1")
        mock_calendar.get_event_by_id = AsyncMock(return_value=event)
        mock_gmail.get_emails_by_keywords = AsyncMock(
            return_value=[_make_email(id="em1")]
        )

        result = await generate_brief(
            event_id="ev1",
            user=_make_user(),
            access_token="tok",
            llm=_make_llm(),
            db=_make_db(),
        )

        types = {s.type for s in result.sources}
        assert "event" in types
        assert "email" in types

    async def test_uses_haiku_router_project_when_available(self, mock_calendar, mock_gmail):
        event = _make_event(title="Ambiguous planning session")
        project = _make_project(name="Alpha", keywords=["alpha-keyword", "roadmap"])
        mock_calendar.get_event_by_id = AsyncMock(return_value=event)
        mock_gmail.get_emails_by_keywords = AsyncMock(return_value=[])
        llm = _make_llm()
        llm.classify = AsyncMock(
            return_value=LLMResponse(
                content="Alpha",
                model="routing",
                tokens_input=7,
                tokens_output=2,
            )
        )

        result = await generate_brief(
            event_id="event-42",
            user=_make_user(),
            access_token="tok",
            llm=llm,
            db=_make_db(projects=[project]),
        )

        keywords_used = mock_gmail.get_emails_by_keywords.call_args[0][0]
        assert "alpha-keyword" in keywords_used
        assert result.project_name == "Alpha"
        assert result.project_id == str(project.id)

    async def test_router_unknown_falls_back_without_project(self, mock_calendar, mock_gmail):
        event = _make_event(title="Quarterly strategy session")
        mock_calendar.get_event_by_id = AsyncMock(return_value=event)
        mock_gmail.get_emails_by_keywords = AsyncMock(return_value=[])
        llm = _make_llm()
        llm.classify = AsyncMock(
            return_value=LLMResponse(
                content="unknown",
                model="routing",
                tokens_input=7,
                tokens_output=2,
            )
        )

        result = await generate_brief(
            event_id="event-42",
            user=_make_user(),
            access_token="tok",
            llm=llm,
            db=_make_db(projects=[_make_project(name="Alpha")]),
        )

        assert result.project_name is None
        assert result.project_id is None

    async def test_router_failure_is_tolerated(self, mock_calendar, mock_gmail):
        event = _make_event(title="Quarterly strategy session")
        mock_calendar.get_event_by_id = AsyncMock(return_value=event)
        mock_gmail.get_emails_by_keywords = AsyncMock(return_value=[])
        llm = _make_llm()
        llm.classify = AsyncMock(side_effect=RuntimeError("router down"))

        result = await generate_brief(
            event_id="event-42",
            user=_make_user(),
            access_token="tok",
            llm=llm,
            db=_make_db(projects=[_make_project(name="Alpha")]),
        )

        assert result.project_name is None

    async def test_drive_docs_are_included_and_limited_to_5(self, mock_calendar, mock_gmail, mock_drive):
        event = _make_event(title="Alpha planning")
        mock_calendar.get_event_by_id = AsyncMock(return_value=event)
        mock_gmail.get_emails_by_keywords = AsyncMock(return_value=[])
        mock_drive.search_docs_by_keywords = AsyncMock(
            return_value=[_make_doc(id=f"doc-{i}", name=f"Doc {i}") for i in range(5)]
        )

        result = await generate_brief(
            event_id="event-42",
            user=_make_user(),
            access_token="tok",
            llm=_make_llm(),
            db=_make_db(projects=[_make_project(name="Alpha")]),
        )

        mock_drive.search_docs_by_keywords.assert_called_once()
        assert mock_drive.search_docs_by_keywords.call_args.kwargs["limit"] == 5
        assert sum(1 for s in result.sources if s.type == "doc") == 5

    async def test_drive_error_is_tolerated(self, mock_calendar, mock_gmail, mock_drive):
        event = _make_event(title="Alpha planning")
        mock_calendar.get_event_by_id = AsyncMock(return_value=event)
        mock_gmail.get_emails_by_keywords = AsyncMock(return_value=[])
        mock_drive.search_docs_by_keywords = AsyncMock(
            side_effect=DriveConnectorError("Drive down")
        )

        result = await generate_brief(
            event_id="event-42",
            user=_make_user(),
            access_token="tok",
            llm=_make_llm(),
            db=_make_db(projects=[_make_project(name="Alpha")]),
        )

        assert isinstance(result, BriefResult)
        assert all(s.type != "doc" for s in result.sources)

    async def test_uses_project_keywords_from_db(self, mock_calendar, mock_gmail):
        """Keywords from matching project are passed to Gmail."""
        event = _make_event(title="Alpha planning session")
        project = _make_project(name="Alpha", keywords=["Alpha", "planning", "roadmap"])
        mock_calendar.get_event_by_id = AsyncMock(return_value=event)
        mock_gmail.get_emails_by_keywords = AsyncMock(return_value=[])

        await generate_brief(
            event_id="event-42",
            user=_make_user(),
            access_token="tok",
            llm=_make_llm(),
            db=_make_db(projects=[project]),
        )

        call_args = mock_gmail.get_emails_by_keywords.call_args
        keywords_used = call_args[0][0]  # first positional argument
        assert "Alpha" in keywords_used
