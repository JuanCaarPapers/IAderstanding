from __future__ import annotations

from openai import AsyncOpenAI

from app.providers.base import LLMProvider, LLMResponse

_CLASSIFY_SYSTEM_PROMPT = (
    "You are a project router. "
    "Given the input text and the list of options, "
    "respond with exactly one option from the list, or the word 'unknown' if none matches. "
    "Output only the option name, nothing else."
)


class OpenAIProvider(LLMProvider):
    """Proveedor LLM que usa la API de OpenAI (GPT-4o).

    Mapping de tokens:
      prompt_tokens     → tokens_input
      completion_tokens → tokens_output
      tokens_cached     = 0  (el caché de OpenAI es automático e invisible en la respuesta)
    """

    SYNTHESIS_MODEL = "gpt-4o"
    ROUTING_MODEL = "gpt-4o-mini"

    def __init__(self, api_key: str) -> None:
        self._client = AsyncOpenAI(api_key=api_key)

    async def synthesize(self, system_prompt: str, user_content: str) -> LLMResponse:
        response = await self._client.chat.completions.create(
            model=self.SYNTHESIS_MODEL,
            temperature=self.TEMPERATURE,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_content},
            ],
        )
        return self._parse(response)

    async def classify(self, text: str, options: list[str]) -> LLMResponse:
        user_content = f"Options: {options}\n\nText: {text}"
        response = await self._client.chat.completions.create(
            model=self.ROUTING_MODEL,
            temperature=self.TEMPERATURE,
            messages=[
                {"role": "system", "content": _CLASSIFY_SYSTEM_PROMPT},
                {"role": "user", "content": user_content},
            ],
        )
        return self._parse(response)

    async def aclose(self) -> None:
        await self._client.close()

    def _parse(self, response: object) -> LLMResponse:
        choice = response.choices[0]
        usage = response.usage
        return LLMResponse(
            content=choice.message.content or "",
            tokens_input=usage.prompt_tokens,
            tokens_output=usage.completion_tokens,
            tokens_cached=0,
            model=response.model,
        )
