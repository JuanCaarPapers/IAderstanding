from __future__ import annotations

from app.core.config import Settings
from app.providers.base import LLMProvider


def get_llm_provider(settings: Settings) -> LLMProvider:
    """Factory que devuelve el LLMProvider configurado en settings.LLM_PROVIDER.

    Los imports son lazy (dentro de cada rama) para que el SDK de OpenAI o Google
    nunca se importe si no es el proveedor activo.

    Raises:
        ValueError: Si el proveedor no es reconocido o si falta el API key.
    """
    provider_name = settings.LLM_PROVIDER.lower()

    if provider_name == "anthropic":
        from app.providers.anthropic_provider import AnthropicProvider

        if not settings.ANTHROPIC_API_KEY:
            raise ValueError(
                "ANTHROPIC_API_KEY está vacío. "
                "Configúralo en .env para usar el proveedor 'anthropic'."
            )
        return AnthropicProvider(api_key=settings.ANTHROPIC_API_KEY)

    if provider_name == "openai":
        from app.providers.openai_provider import OpenAIProvider

        if not settings.OPENAI_API_KEY:
            raise ValueError(
                "OPENAI_API_KEY está vacío. "
                "Configúralo en .env para usar el proveedor 'openai'."
            )
        return OpenAIProvider(api_key=settings.OPENAI_API_KEY)

    if provider_name == "google":
        from app.providers.google_provider import GoogleProvider

        if not settings.GEMINI_API_KEY:
            raise ValueError(
                "GEMINI_API_KEY está vacío. "
                "Configúralo en .env para usar el proveedor 'google'."
            )
        return GoogleProvider(
            api_key=settings.GEMINI_API_KEY,
            synthesis_model=settings.GEMINI_SYNTHESIS_MODEL,
            routing_model=settings.GEMINI_ROUTING_MODEL,
        )

    raise ValueError(
        f"Proveedor LLM desconocido: '{settings.LLM_PROVIDER}'. "
        "Valores válidos: 'anthropic', 'openai', 'google'."
    )
