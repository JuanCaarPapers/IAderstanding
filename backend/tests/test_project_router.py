"""Tests para app.services.project_router — route_project()."""
from __future__ import annotations

import uuid
from unittest.mock import AsyncMock, MagicMock

import pytest

from app.db.models import Project
from app.providers.base import LLMResponse
from app.services.project_router import ProjectRouteResult, route_project


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _make_project(name: str) -> Project:
    p = MagicMock(spec=Project)
    p.id = uuid.uuid4()
    p.name = name
    p.is_active = True
    return p


def _make_llm(classify_return: str = "unknown") -> AsyncMock:
    llm = AsyncMock()
    llm.classify = AsyncMock(
        return_value=LLMResponse(
            content=classify_return,
            tokens_input=10,
            tokens_output=5,
        )
    )
    return llm


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------


class TestRouteProject:
    async def test_returns_matching_project_when_llm_classifies_correctly(self):
        project = _make_project("Alpha")
        llm = _make_llm(classify_return="Alpha")

        result = await route_project("reunión sobre Alpha", [project], llm)

        assert result.project is project
        assert result.llm_response is not None

    async def test_returns_none_when_llm_returns_unknown(self):
        project = _make_project("Beta")
        llm = _make_llm(classify_return="unknown")

        result = await route_project("texto sin proyecto claro", [project], llm)

        assert result.project is None
        assert result.llm_response is not None

    async def test_returns_none_when_no_projects(self):
        llm = _make_llm(classify_return="Alpha")

        result = await route_project("texto", [], llm)

        assert result.project is None
        llm.classify.assert_not_called()

    async def test_returns_none_when_llm_classify_raises(self):
        project = _make_project("Gamma")
        llm = AsyncMock()
        llm.classify = AsyncMock(side_effect=RuntimeError("API timeout"))

        result = await route_project("texto", [project], llm)

        assert result.project is None
        assert result.llm_response is None

    async def test_passes_project_names_as_options_to_llm(self):
        projects = [_make_project("Alpha"), _make_project("Beta"), _make_project("Gamma")]
        llm = _make_llm(classify_return="Beta")

        await route_project("texto", projects, llm)

        called_options = llm.classify.call_args[0][1]
        assert set(called_options) == {"Alpha", "Beta", "Gamma"}

    async def test_returns_none_when_llm_returns_unrecognized_name(self):
        project = _make_project("Alpha")
        llm = _make_llm(classify_return="Delta")

        result = await route_project("texto", [project], llm)

        assert result.project is None

    async def test_strips_whitespace_from_llm_response(self):
        project = _make_project("Alpha")
        llm = _make_llm(classify_return="  Alpha  ")

        result = await route_project("texto", [project], llm)

        assert result.project is project

    async def test_multiple_projects_returns_correct_match(self):
        p1 = _make_project("Alpha")
        p2 = _make_project("Beta")
        llm = _make_llm(classify_return="Beta")

        result = await route_project("texto sobre beta", [p1, p2], llm)

        assert result.project is p2
