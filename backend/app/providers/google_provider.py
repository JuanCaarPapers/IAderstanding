from __future__ import annotations

from google import genai
from google.genai import types as genai_types

from app.providers.base import LLMProvider, LLMResponse

_CLASSIFY_SYSTEM_PROMPT = (
    "You are a project router. "
    "Given the input text and the list of options, "
    "respond with exactly one option from the list, or the word 'unknown' if none matches. "
    "Output only the option name, nothing else."
)


class GoogleProvider(LLMProvider):
    """Proveedor LLM que usa Google Generative AI SDK (google-genai).

    Usa el cliente asíncrono oficial: `genai.Client(api_key=...)`.

    Mapping de tokens:
      usage_metadata.prompt_token_count     → tokens_input
      usage_metadata.candidates_token_count → tokens_output
      tokens_cached                         = 0
    """

    SYNTHESIS_MODEL = "gemini-3-flash-preview"
    ROUTING_MODEL = "gemini-2.5-flash-lite"

    def __init__(
        self,
        api_key: str,
        synthesis_model: str | None = None,
        routing_model: str | None = None,
    ) -> None:
        self._client = genai.Client(api_key=api_key)
        self.synthesis_model = synthesis_model or self.SYNTHESIS_MODEL
        self.routing_model = routing_model or self.ROUTING_MODEL

    async def synthesize(self, system_prompt: str, user_content: str) -> LLMResponse:
        response = await self._client.aio.models.generate_content(
            model=self.synthesis_model,
            contents=user_content,
            config=genai_types.GenerateContentConfig(
                system_instruction=system_prompt,
                temperature=self.TEMPERATURE,
            ),
        )
        return self._parse(response, self.synthesis_model)

    async def classify(self, text: str, options: list[str]) -> LLMResponse:
        user_content = f"Options: {options}\n\nText: {text}"
        response = await self._client.aio.models.generate_content(
            model=self.routing_model,
            contents=user_content,
            config=genai_types.GenerateContentConfig(
                system_instruction=_CLASSIFY_SYSTEM_PROMPT,
                temperature=self.TEMPERATURE,
            ),
        )
        return self._parse(response, self.routing_model)

    def _parse(self, response: object, model_name: str) -> LLMResponse:
        usage = response.usage_metadata
        return LLMResponse(
            content=response.text,
            tokens_input=usage.prompt_token_count,
            tokens_output=usage.candidates_token_count,
            tokens_cached=0,
            model=model_name,
        )
