from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import audit, auth, brief, digest, health, projects
from app.core.config import settings
from app.db.session import engine
from app.db.base import Base
from app.providers import get_llm_provider


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.llm = get_llm_provider(settings)
    yield
    await app.state.llm.aclose()
    await engine.dispose()


app = FastAPI(
    title="Ianderstanding API",
    version=settings.APP_VERSION,
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router)
app.include_router(auth.router)
app.include_router(projects.router)
app.include_router(digest.router)
app.include_router(brief.router)
app.include_router(audit.router)
