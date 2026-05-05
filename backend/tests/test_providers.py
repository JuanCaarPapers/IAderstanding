"""Tests para la capa de abstracción LLMProvider.

Todos los tests están mockeados — ninguno hace llamadas reales a APIs externas.
asyncio_mode = auto (pytest.ini), no hace falta @pytest.mark.asyncio.
"""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.core.config import Settings
from app.providers.base import LLMProvider, LLMResponse
from app.providers.anthropic_provider import AnthropicProvider
from app.providers.openai_provider import OpenAIProvider
from app.providers.google_provider import GoogleProvider
from app.providers.factory import get_llm_provider


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


class DummyProvider(LLMProvider):
    async def synthesize(self, system_prompt: str, user_content: str) -> LLMResponse:
        return LLMResponse(content="", model="dummy", tokens_input=0, tokens_output=0)

    async def classify(self, text: str, options: list[str]) -> LLMResponse:
        return LLMResponse(content="unknown", model="dummy", tokens_input=0, tokens_output=0)


def _make_anthropic_response(
    text: str = "respuesta",
    input_tokens: int = 100,
    output_tokens: int = 50,
    cached_tokens: int | None = 30,
    model: str = "claude-sonnet-4-20250514",
) -> MagicMock:
    usage = MagicMock()
    usage.input_tokens = input_tokens
    usage.output_tokens = output_tokens
    usage.cache_read_input_tokens = cached_tokens

    content_block = MagicMock()
    content_block.text = text

    response = MagicMock()
    response.content = [content_block]
    response.usage = usage
    response.model = model
    return response


def _make_openai_response(
    text: str = "respuesta",
    prompt_tokens: int = 80,
    completion_tokens: int = 40,
    model: str = "gpt-4o",
) -> MagicMock:
    usage = MagicMock()
    usage.prompt_tokens = prompt_tokens
    usage.completion_tokens = completion_tokens

    message = MagicMock()
    message.content = text

    choice = MagicMock()
    choice.message = message

    response = MagicMock()
    response.choices = [choice]
    response.usage = usage
    response.model = model
    return response


def _make_google_response(
    text: str = "respuesta",
    prompt_tokens: int = 60,
    candidate_tokens: int = 35,
) -> MagicMock:
    usage = MagicMock()
    usage.prompt_token_count = prompt_tokens
    usage.candidates_token_count = candidate_tokens

    response = MagicMock()
    response.text = text
    response.usage_metadata = usage
    return response


# ---------------------------------------------------------------------------
# LLMProvider base contract
# ---------------------------------------------------------------------------


class TestLlmProviderBase:
    async def test_default_aclose_is_noop_for_providers_without_client_close(self):
        provider = DummyProvider()

        assert await provider.aclose() is None


# ---------------------------------------------------------------------------
# AnthropicProvider
# ---------------------------------------------------------------------------


class TestAnthropicProvider:
    @pytest.fixture
    def mock_client(self):
        with patch("app.providers.anthropic_provider.anthropic.AsyncAnthropic") as mock_cls:
            client = AsyncMock()
            mock_cls.return_value = client
            yield client

    async def test_synthesize_returns_llm_response(self, mock_client):
        mock_client.messages.create = AsyncMock(
            return_value=_make_anthropic_response(
                text="síntesis", input_tokens=100, output_tokens=50, cached_tokens=30
            )
        )
        provider = AnthropicProvider(api_key="sk-test")
        result = await provider.synthesize("system", "user msg")

        assert isinstance(result, LLMResponse)
        assert result.content == "síntesis"
        assert result.tokens_input == 100
        assert result.tokens_output == 50
        assert result.tokens_cached == 30
        assert result.model == "claude-sonnet-4-20250514"

    async def test_classify_returns_llm_response(self, mock_client):
        mock_client.messages.create = AsyncMock(
            return_value=_make_anthropic_response(
                text="proyecto-alpha", model="claude-haiku-4-20250514"
            )
        )
        provider = AnthropicProvider(api_key="sk-test")
        result = await provider.classify("email sobre alpha", ["proyecto-alpha", "beta"])

        assert result.content == "proyecto-alpha"

    async def test_cache_control_present_on_synthesize(self, mock_client):
        mock_client.messages.create = AsyncMock(
            return_value=_make_anthropic_response()
        )
        provider = AnthropicProvider(api_key="sk-test")
        await provider.synthesize("mi system prompt", "user")

        _, kwargs = mock_client.messages.create.call_args
        system_block = kwargs["system"][0]
        assert system_block["cache_control"] == {"type": "ephemeral"}
        assert system_block["text"] == "mi system prompt"

    async def test_cache_control_present_on_classify(self, mock_client):
        mock_client.messages.create = AsyncMock(
            return_value=_make_anthropic_response()
        )
        provider = AnthropicProvider(api_key="sk-test")
        await provider.classify("texto", ["a", "b"])

        _, kwargs = mock_client.messages.create.call_args
        assert kwargs["system"][0]["cache_control"] == {"type": "ephemeral"}

    async def test_tokens_cached_defaults_to_zero_when_none(self, mock_client):
        mock_client.messages.create = AsyncMock(
            return_value=_make_anthropic_response(cached_tokens=None)
        )
        provider = AnthropicProvider(api_key="sk-test")
        result = await provider.synthesize("system", "user")

        assert result.tokens_cached == 0

    async def test_synthesize_uses_synthesis_model(self, mock_client):
        mock_client.messages.create = AsyncMock(return_value=_make_anthropic_response())
        provider = AnthropicProvider(api_key="sk-test")
        await provider.synthesize("s", "u")

        _, kwargs = mock_client.messages.create.call_args
        assert kwargs["model"] == AnthropicProvider.SYNTHESIS_MODEL

    async def test_classify_uses_routing_model(self, mock_client):
        mock_client.messages.create = AsyncMock(return_value=_make_anthropic_response())
        provider = AnthropicProvider(api_key="sk-test")
        await provider.classify("texto", ["a"])

        _, kwargs = mock_client.messages.create.call_args
        assert kwargs["model"] == AnthropicProvider.ROUTING_MODEL

    async def test_aclose_closes_underlying_client(self, mock_client):
        provider = AnthropicProvider(api_key="sk-test")

        await provider.aclose()

        mock_client.aclose.assert_awaited_once()


# ---------------------------------------------------------------------------
# OpenAIProvider
# ---------------------------------------------------------------------------


class TestOpenAIProvider:
    @pytest.fixture
    def mock_client(self):
        with patch("app.providers.openai_provider.AsyncOpenAI") as mock_cls:
            client = AsyncMock()
            mock_cls.return_value = client
            yield client

    async def test_synthesize_returns_llm_response(self, mock_client):
        mock_client.chat.completions.create = AsyncMock(
            return_value=_make_openai_response(
                text="resultado", prompt_tokens=80, completion_tokens=40
            )
        )
        provider = OpenAIProvider(api_key="sk-test")
        result = await provider.synthesize("system", "user")

        assert isinstance(result, LLMResponse)
        assert result.content == "resultado"
        assert result.tokens_input == 80
        assert result.tokens_output == 40
        assert result.tokens_cached == 0

    async def test_classify_uses_routing_model(self, mock_client):
        mock_client.chat.completions.create = AsyncMock(
            return_value=_make_openai_response()
        )
        provider = OpenAIProvider(api_key="sk-test")
        await provider.classify("texto", ["a", "b"])

        _, kwargs = mock_client.chat.completions.create.call_args
        assert kwargs["model"] == OpenAIProvider.ROUTING_MODEL

    async def test_tokens_cached_always_zero(self, mock_client):
        mock_client.chat.completions.create = AsyncMock(
            return_value=_make_openai_response()
        )
        provider = OpenAIProvider(api_key="sk-test")
        result = await provider.synthesize("s", "u")

        assert result.tokens_cached == 0

    async def test_synthesize_uses_synthesis_model(self, mock_client):
        mock_client.chat.completions.create = AsyncMock(
            return_value=_make_openai_response()
        )
        provider = OpenAIProvider(api_key="sk-test")
        await provider.synthesize("s", "u")

        _, kwargs = mock_client.chat.completions.create.call_args
        assert kwargs["model"] == OpenAIProvider.SYNTHESIS_MODEL

    async def test_aclose_closes_underlying_client(self, mock_client):
        provider = OpenAIProvider(api_key="sk-test")

        await provider.aclose()

        mock_client.close.assert_awaited_once()


# ---------------------------------------------------------------------------
# GoogleProvider
# ---------------------------------------------------------------------------


class TestGoogleProvider:
    @pytest.fixture
    def mock_genai_client(self):
        with patch("app.providers.google_provider.genai.Client") as mock_client_cls:
            client = MagicMock()
            # client.aio.models.generate_content es la llamada async
            client.aio.models.generate_content = AsyncMock()
            mock_client_cls.return_value = client
            yield client

    async def test_synthesize_returns_llm_response(self, mock_genai_client):
        mock_genai_client.aio.models.generate_content = AsyncMock(
            return_value=_make_google_response(
                text="gemini output", prompt_tokens=60, candidate_tokens=35
            )
        )
        provider = GoogleProvider(api_key="AIza-test")
        result = await provider.synthesize("system", "user")

        assert isinstance(result, LLMResponse)
        assert result.content == "gemini output"
        assert result.tokens_input == 60
        assert result.tokens_output == 35
        assert result.tokens_cached == 0
        assert result.model == GoogleProvider.SYNTHESIS_MODEL

    async def test_classify_uses_routing_model(self, mock_genai_client):
        mock_genai_client.aio.models.generate_content = AsyncMock(
            return_value=_make_google_response()
        )
        provider = GoogleProvider(api_key="AIza-test")
        await provider.classify("texto", ["a", "b"])

        _, kwargs = mock_genai_client.aio.models.generate_content.call_args
        assert kwargs["model"] == GoogleProvider.ROUTING_MODEL

    async def test_uses_configured_models(self, mock_genai_client):
        mock_genai_client.aio.models.generate_content = AsyncMock(
            return_value=_make_google_response()
        )
        provider = GoogleProvider(
            api_key="AIza-test",
            synthesis_model="gemini-custom-synthesis",
            routing_model="gemini-custom-routing",
        )

        await provider.synthesize("system", "user")
        _, synth_kwargs = mock_genai_client.aio.models.generate_content.call_args
        assert synth_kwargs["model"] == "gemini-custom-synthesis"

        await provider.classify("texto", ["a", "b"])
        _, route_kwargs = mock_genai_client.aio.models.generate_content.call_args
        assert route_kwargs["model"] == "gemini-custom-routing"

    async def test_tokens_cached_always_zero(self, mock_genai_client):
        mock_genai_client.aio.models.generate_content = AsyncMock(
            return_value=_make_google_response()
        )
        provider = GoogleProvider(api_key="AIza-test")
        result = await provider.synthesize("s", "u")

        assert result.tokens_cached == 0


# ---------------------------------------------------------------------------
# Factory
# ---------------------------------------------------------------------------


class TestGetLlmProvider:
    def _settings(self, **kwargs) -> Settings:
        defaults = {
            "LLM_PROVIDER": "anthropic",
            "ANTHROPIC_API_KEY": "sk-ant",
            "OPENAI_API_KEY": "",
            "GEMINI_API_KEY": "",
            "GEMINI_SYNTHESIS_MODEL": "gemini-3-flash-preview",
            "GEMINI_ROUTING_MODEL": "gemini-2.5-flash-lite",
        }
        defaults.update(kwargs)
        return Settings(**defaults)

    def test_returns_anthropic_provider(self):
        settings = self._settings(LLM_PROVIDER="anthropic", ANTHROPIC_API_KEY="sk-ant")
        with patch("app.providers.anthropic_provider.anthropic.AsyncAnthropic"):
            provider = get_llm_provider(settings)
        assert isinstance(provider, AnthropicProvider)

    def test_returns_openai_provider(self):
        settings = self._settings(LLM_PROVIDER="openai", OPENAI_API_KEY="sk-oai")
        with patch("app.providers.openai_provider.AsyncOpenAI"):
            provider = get_llm_provider(settings)
        assert isinstance(provider, OpenAIProvider)

    def test_returns_google_provider(self):
        settings = self._settings(LLM_PROVIDER="google", GEMINI_API_KEY="AIza-test")
        with patch("app.providers.google_provider.genai.Client"):
            provider = get_llm_provider(settings)
        assert isinstance(provider, GoogleProvider)

    def test_google_provider_uses_gemini_api_key(self):
        settings = self._settings(LLM_PROVIDER="google", GEMINI_API_KEY="AIza-gemini")
        with patch("app.providers.google_provider.genai.Client") as mock_client:
            provider = get_llm_provider(settings)

        assert isinstance(provider, GoogleProvider)
        mock_client.assert_called_once_with(api_key="AIza-gemini")

    def test_google_provider_uses_configured_models_from_settings(self):
        settings = self._settings(
            LLM_PROVIDER="google",
            GEMINI_API_KEY="AIza-test",
            GEMINI_SYNTHESIS_MODEL="gemini-synth",
            GEMINI_ROUTING_MODEL="gemini-route",
        )
        with patch("app.providers.google_provider.genai.Client"):
            provider = get_llm_provider(settings)

        assert provider.synthesis_model == "gemini-synth"
        assert provider.routing_model == "gemini-route"

    def test_raises_on_unknown_provider(self):
        settings = self._settings(LLM_PROVIDER="unknown_llm")
        with pytest.raises(ValueError, match="unknown_llm"):
            get_llm_provider(settings)

    def test_raises_on_missing_anthropic_key(self):
        settings = self._settings(LLM_PROVIDER="anthropic", ANTHROPIC_API_KEY="")
        with pytest.raises(ValueError, match="ANTHROPIC_API_KEY"):
            get_llm_provider(settings)

    def test_raises_on_missing_openai_key(self):
        settings = self._settings(LLM_PROVIDER="openai", OPENAI_API_KEY="")
        with pytest.raises(ValueError, match="OPENAI_API_KEY"):
            get_llm_provider(settings)

    def test_raises_on_missing_google_key(self):
        settings = self._settings(LLM_PROVIDER="google", GEMINI_API_KEY="")
        with pytest.raises(ValueError, match="GEMINI_API_KEY"):
            get_llm_provider(settings)

    def test_provider_name_case_insensitive(self):
        settings = self._settings(LLM_PROVIDER="ANTHROPIC", ANTHROPIC_API_KEY="sk-ant")
        with patch("app.providers.anthropic_provider.anthropic.AsyncAnthropic"):
            provider = get_llm_provider(settings)
        assert isinstance(provider, AnthropicProvider)
