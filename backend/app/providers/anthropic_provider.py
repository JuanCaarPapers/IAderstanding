from __future__ import annotations

import anthropic

from app.providers.base import LLMProvider, LLMResponse

# Prompts de clasificación estáticos — string constante para preservar el caché de Anthropic
_CLASSIFY_SYSTEM_PROMPT = (
    "You are a project router. "
    "Given the input text and the list of options, "
    "respond with exactly one option from the list, or the word 'unknown' if none matches. "
    "Output only the option name, nothing else."
)


class AnthropicProvider(LLMProvider):
    """Proveedor LLM que usa la API de Anthropic (Claude).

    Preserva cache_control: {"type": "ephemeral"} en el bloque system de cada llamada
    para maximizar el hit rate del prompt cache (objetivo >80% según CLAUDE.md).
    """

    SYNTHESIS_MODEL = "claude-sonnet-4-20250514"
    ROUTING_MODEL = "claude-haiku-4-20250514"

    def __init__(self, api_key: str) -> None:
        self._client = anthropic.AsyncAnthropic(api_key=api_key)

    async def synthesize(self, system_prompt: str, user_content: str) -> LLMResponse:
        """Llama a claude-sonnet con cache_control en el system prompt."""
        response = await self._client.messages.create(
            model=self.SYNTHESIS_MODEL,
            max_tokens=2048,
            temperature=self.TEMPERATURE,
            system=[
                {
                    "type": "text",
                    "text": system_prompt,
                    "cache_control": {"type": "ephemeral"},
                }
            ],
            messages=[{"role": "user", "content": user_content}],
        )
        return self._parse(response)

    async def classify(self, text: str, options: list[str]) -> LLMResponse:
        """Llama a claude-haiku para clasificación/routing de proyectos."""
        user_content = f"Options: {options}\n\nText: {text}"
        response = await self._client.messages.create(
            model=self.ROUTING_MODEL,
            max_tokens=64,  # La respuesta es solo un nombre de proyecto
            temperature=self.TEMPERATURE,
            system=[
                {
                    "type": "text",
                    "text": _CLASSIFY_SYSTEM_PROMPT,
                    "cache_control": {"type": "ephemeral"},
                }
            ],
            messages=[{"role": "user", "content": user_content}],
        )
        return self._parse(response)

    async def aclose(self) -> None:
        await self._client.aclose()

    def _parse(self, response: anthropic.types.Message) -> LLMResponse:
        usage = response.usage
        return LLMResponse(
            content=response.content[0].text,
            tokens_input=usage.input_tokens,
            tokens_output=usage.output_tokens,
            # cache_read_input_tokens puede ser None si no hay cache hit
            tokens_cached=getattr(usage, "cache_read_input_tokens", 0) or 0,
            model=response.model,
        )
