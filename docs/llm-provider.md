# LLM Provider Guide

Guía para usar, extender y depurar la capa `LLMProvider`. Objetivo: cambiar modelos/proveedores sin tocar servicios de producto, medir gasto y comparar calidad.

## Concepto

`LLMProvider` es interfaz Strategy para IA:

```python
class LLMProvider(ABC):
    TEMPERATURE = 0.7

    async def synthesize(self, system_prompt: str, user_content: str) -> LLMResponse:
        ...

    async def classify(self, text: str, options: list[str]) -> LLMResponse:
        ...
```

Respuesta normalizada:

```python
@dataclass
class LLMResponse:
    content: str
    tokens_input: int
    tokens_output: int
    tokens_cached: int = 0
    model: str = ""
```

Uso esperado:

- `synthesize(...)`: módulos de síntesis, como digest, brief, portfolio, report, chat.
- `classify(...)`: routing barato, como project router.
- Servicios nunca importan SDKs directos. Usan `LLMProvider`.

## Proveedores Actuales

| Provider | Env `LLM_PROVIDER` | Synthesis | Routing | Cache | Producción |
|---|---|---|---|---|---|
| **Anthropic (Claude)** | `anthropic` | **Claude Sonnet 4.6** | **Claude Haiku 4.5** | `tokens_cached` real | ✅ Default |
| OpenAI | `openai` | `gpt-4o` | `gpt-4o-mini` | `0` por ahora | Opcional |
| Google Gemini | `google` | configurable | configurable | `0` por ahora | Opcional |

**Producción:** Anthropic Claude es el proveedor por defecto. Sonnet 4.6 para síntesis (digests, briefs), Haiku 4.5 para routing eficiente (clasificación de proyectos).

Temperature global:

```python
TEMPERATURE = 0.7
```

La clase base bloquea proveedores con `TEMPERATURE > 0.8`.

## Configuración

### Setup Producción (Anthropic Claude)

```bash
LLM_PROVIDER=anthropic
ANTHROPIC_API_KEY=sk-ant-...
```

Listo. Claude Sonnet 4.6 + Haiku 4.5 activos.

### Otros Proveedores (Opcional)

OpenAI:
```bash
LLM_PROVIDER=openai
OPENAI_API_KEY=sk-...
```

Google Gemini (requiere también OAuth Workspace):
```bash
LLM_PROVIDER=google
GEMINI_API_KEY=...
GEMINI_SYNTHESIS_MODEL=gemini-3-flash-preview
GEMINI_ROUTING_MODEL=gemini-2.5-flash-lite
GOOGLE_CLIENT_ID=...
GOOGLE_CLIENT_SECRET=...
```

Reglas:

- `LLM_PROVIDER` acepta `anthropic` (default), `openai`, `google`.
- `GOOGLE_CLIENT_ID` y `GOOGLE_CLIENT_SECRET` conectan Gmail, Calendar y Drive via OAuth Workspace.
- Para `LLM_PROVIDER=google`, necesitas OAuth Workspace para datos + `GEMINI_API_KEY` para IA.
- Modelos se cambian por env, sin tocar código.

## Factory

FastAPI crea provider en lifespan:

```python
app.state.llm = get_llm_provider(settings)
```

Rutas reciben provider vía dependency:

```python
llm: LLMProvider = Depends(get_llm)
```

Servicios reciben provider explícito:

```python
result = await generate_digest(
    user=current_user,
    access_token=access_token,
    llm=llm,
    db=db,
)
```

Esto hace tests simples: se pasa `AsyncMock` con `synthesize`/`classify`.

## Uso En Servicios

### Synthesis

```python
response = await llm.synthesize(DIGEST_SYSTEM_PROMPT, context)
```

Reglas:

- `system_prompt` debe ser constante estática en `app/prompts/`.
- Contexto dinámico va en `user_content`.
- OAuth tokens nunca entran a `system_prompt` ni `user_content`.
- Email/doc bodies no entran ni se guardan.

### Classification

```python
response = await llm.classify(text, project_names)
```

Contrato:

- Provider debe responder un nombre exacto de `options` o `"unknown"`.
- Servicio debe validar match exacto.
- Fallo de routing debe ser tolerado si el módulo puede seguir sin proyecto.

Project router actual:

```python
routing = await route_project(text, projects, llm)
project = routing.project
```

## Token Accounting

Cada `LLMResponse` trae:

- `tokens_input`: tokens prompt/user facturados o reportados.
- `tokens_output`: tokens respuesta.
- `tokens_cached`: cache read tokens si proveedor lo expone.
- `model`: modelo real usado.

Audit actual:

```python
AuditLog(
    module="brief",
    sources=[...],
    tokens_input=routing.tokens_input + synthesis.tokens_input,
    tokens_output=routing.tokens_output + synthesis.tokens_output,
    tokens_cached=routing.tokens_cached + synthesis.tokens_cached,
    error=None,
)
```

Para comparar gasto por proveedor:

1. Ejecutar mismo caso con `LLM_PROVIDER=anthropic`.
2. Ejecutar mismo caso con `LLM_PROVIDER=google`.
3. Comparar `audit_logs.tokens_input`, `tokens_output`, `tokens_cached`, `module`, `created_at`.
4. Calcular coste externo con tabla de precios del proveedor/modelo.

Consulta útil:

```sql
SELECT
  module,
  tokens_input,
  tokens_output,
  tokens_cached,
  error,
  created_at
FROM audit_logs
ORDER BY created_at DESC
LIMIT 20;
```

## Debugging

### Ver provider activo

```bash
docker compose exec backend python - <<'PY'
from app.core.config import settings
from app.providers.factory import get_llm_provider

p = get_llm_provider(settings)
print(type(p).__name__)
print(getattr(p, "synthesis_model", getattr(p, "SYNTHESIS_MODEL", None)))
print(getattr(p, "routing_model", getattr(p, "ROUTING_MODEL", None)))
PY
```

### Probar Gemini

`.env`:

```bash
LLM_PROVIDER=google
GEMINI_API_KEY=...
GEMINI_SYNTHESIS_MODEL=gemini-3-flash-preview
GEMINI_ROUTING_MODEL=gemini-2.5-flash-lite
```

Restart backend:

```bash
docker compose up --build backend
```

Smoke:

```bash
curl -H "Authorization: Bearer $TOKEN" \
  http://localhost:8000/api/digest/today
```

### Probar Anthropic

`.env`:

```bash
LLM_PROVIDER=anthropic
ANTHROPIC_API_KEY=...
```

Anthropic provider should write `tokens_cached` when cache hits occur.

## Añadir Nuevo Provider

1. Crear archivo en `backend/app/providers/<name>_provider.py`.
2. Subclass `LLMProvider`.
3. Implementar `synthesize`, `classify`, `_parse`.
4. Mapear usage a `LLMResponse`.
5. Añadir rama en `get_llm_provider`.
6. Añadir env vars en `Settings` y `.env.example`.
7. Añadir tests en `backend/tests/test_providers.py`.

Skeleton:

```python
class NewProvider(LLMProvider):
    SYNTHESIS_MODEL = "model-large"
    ROUTING_MODEL = "model-small"

    def __init__(self, api_key: str) -> None:
        self._client = Client(api_key=api_key)

    async def synthesize(self, system_prompt: str, user_content: str) -> LLMResponse:
        response = await self._client.generate(...)
        return self._parse(response)

    async def classify(self, text: str, options: list[str]) -> LLMResponse:
        response = await self._client.generate(...)
        return self._parse(response)
```

## Testing

Focused provider tests:

```bash
docker compose exec backend pytest tests/test_providers.py -q
```

Full backend:

```bash
docker compose exec backend pytest -q
```

Tests must verify:

- Correct provider selected by env.
- Missing key raises clear error.
- Model names passed to SDK call.
- Usage tokens parse correctly.
- `tokens_cached=0` if provider lacks cache reporting.
- `classify` uses routing model, not synthesis model.

## Future Debug Hooks

Useful additions later:

- Store `model` in `AuditLog`.
- Store `provider` in `AuditLog`.
- Store latency ms per LLM call.
- Store cache creation tokens separately from cache read tokens.
- Add admin endpoint: latest LLM calls, cost estimate, error rate.
- Add replay endpoint for sanitized prompts in dev only.
- Add provider A/B compare command for same sanitized input.

Keep debug data sanitized:

- No OAuth tokens.
- No full email/doc bodies.
- No secrets.
- Only metadata, prompt constants, token counts, model/provider, timing, error class.
