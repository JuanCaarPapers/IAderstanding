from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from httpx import ASGITransport, AsyncClient
from starlette.requests import Request

from app import main
from app.api.routes.digest import DigestResponse
from app.core.dependencies import get_current_oauth_token, get_current_user, get_llm
from app.db.session import get_db
from app.prompts.brief import BRIEF_SYSTEM_PROMPT
from app.prompts.digest import DIGEST_SYSTEM_PROMPT
from app.services.digest import DigestResult


async def test_lifespan_creates_and_closes_llm_provider(monkeypatch):
    llm = AsyncMock()
    dispose = AsyncMock()
    monkeypatch.setattr(main, "engine", SimpleNamespace(dispose=dispose))

    with patch("app.main.get_llm_provider", return_value=llm) as factory:
        async with main.lifespan(main.app):
            assert main.app.state.llm is llm

    factory.assert_called_once_with(main.settings)
    llm.aclose.assert_awaited_once()
    dispose.assert_awaited_once()


def test_get_llm_returns_provider_from_app_state():
    provider = object()
    request = Request(
        {
            "type": "http",
            "method": "GET",
            "path": "/",
            "headers": [],
            "app": SimpleNamespace(state=SimpleNamespace(llm=provider)),
        }
    )

    assert get_llm(request) is provider


def test_app_exposes_ianderstanding_openapi_title():
    assert main.app.title == "Ianderstanding API"


def test_module_prompts_use_ianderstanding_branding():
    prompts = [DIGEST_SYSTEM_PROMPT, BRIEF_SYSTEM_PROMPT]
    legacy_brand = "Eva" + "lia"

    assert all(isinstance(prompt, str) for prompt in prompts)
    assert all("Ianderstanding" in prompt for prompt in prompts)
    assert all(legacy_brand not in prompt for prompt in prompts)


async def test_digest_endpoint_passes_app_state_llm_provider_to_service():
    user = SimpleNamespace(id="user-1")
    llm = AsyncMock()
    db = AsyncMock()
    main.app.state.llm = llm

    async def override_user():
        return user

    async def override_token():
        return "oauth-token"

    async def override_db():
        yield db

    main.app.dependency_overrides[get_current_user] = override_user
    main.app.dependency_overrides[get_current_oauth_token] = override_token
    main.app.dependency_overrides[get_db] = override_db

    with patch(
        "app.api.routes.digest.generate_digest",
        new=AsyncMock(return_value=DigestResult(content="ok", sources=[])),
    ) as generate_digest:
        async with AsyncClient(
            transport=ASGITransport(app=main.app),
            base_url="http://test",
        ) as client:
            response = await client.get("/api/digest")

    main.app.dependency_overrides.clear()

    assert response.status_code == 200
    assert DigestResponse(**response.json()).content == "ok"
    generate_digest.assert_awaited_once_with(
        user=user,
        access_token="oauth-token",
        llm=llm,
        db=db,
    )


async def test_digest_today_endpoint_is_available():
    user = SimpleNamespace(id="user-1")
    llm = AsyncMock()
    db = AsyncMock()
    main.app.state.llm = llm

    async def override_user():
        return user

    async def override_token():
        return "oauth-token"

    async def override_db():
        yield db

    main.app.dependency_overrides[get_current_user] = override_user
    main.app.dependency_overrides[get_current_oauth_token] = override_token
    main.app.dependency_overrides[get_db] = override_db

    with patch(
        "app.api.routes.digest.generate_digest",
        new=AsyncMock(return_value=DigestResult(content="ok", sources=[])),
    ):
        async with AsyncClient(
            transport=ASGITransport(app=main.app),
            base_url="http://test",
        ) as client:
            response = await client.get("/api/digest/today")

    main.app.dependency_overrides.clear()

    assert response.status_code == 200
    payload = DigestResponse(**response.json())
    assert payload.content == "ok"
    assert payload.generated_at is not None
