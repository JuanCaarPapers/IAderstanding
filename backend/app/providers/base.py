from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field


@dataclass
class LLMResponse:
    """Respuesta normalizada de cualquier proveedor LLM."""

    content: str
    tokens_input: int
    tokens_output: int
    tokens_cached: int = 0  # Solo Anthropic lo rellena; el resto devuelve 0
    model: str = ""         # Modelo real utilizado (útil para audit)


class LLMProvider(ABC):
    """Interfaz Strategy para todos los backends LLM.

    Cada subclase declara:
      - SYNTHESIS_MODEL : modelo de síntesis (equivalente a Sonnet)
      - ROUTING_MODEL   : modelo de clasificación (equivalente a Haiku)

    TEMPERATURE está fijada a 0.7 para todos los proveedores (máx 0.8 según CLAUDE.md).
    """

    SYNTHESIS_MODEL: str
    ROUTING_MODEL: str
    TEMPERATURE: float = 0.7

    def __init_subclass__(cls, **kwargs: object) -> None:
        super().__init_subclass__(**kwargs)
        # Guardia en tiempo de definición: nadie puede subir la temperatura
        if hasattr(cls, "TEMPERATURE") and cls.TEMPERATURE > 0.8:
            raise TypeError(
                f"{cls.__name__}.TEMPERATURE={cls.TEMPERATURE} excede el máximo permitido (0.8)"
            )

    @abstractmethod
    async def synthesize(self, system_prompt: str, user_content: str) -> LLMResponse:
        """Llama al modelo Sonnet-tier.

        Usar para: digest, meeting brief, portfolio, report, chat.
        """
        ...

    @abstractmethod
    async def classify(self, text: str, options: list[str]) -> LLMResponse:
        """Llama al modelo Haiku-tier (routing).

        Devuelve uno de los valores de `options` o la cadena 'unknown'.
        """
        ...

    async def aclose(self) -> None:
        """Libera conexiones del cliente HTTP subyacente. Sobreescribir si el cliente lo soporta."""
