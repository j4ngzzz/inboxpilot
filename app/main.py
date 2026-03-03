from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes.diagnostics import router as diagnostics_router
from app.api.routes.diagnostics import ws_router as diagnostics_ws_router
from app.api.routes.dmarc_reports import router as dmarc_router
from app.api.routes.domains import router as domains_router
from app.config import get_settings


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    # Startup
    yield
    # Shutdown


settings = get_settings()

app = FastAPI(
    title="InboxPilot",
    description="Email deliverability diagnostic API",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


app.include_router(diagnostics_router)
app.include_router(diagnostics_ws_router)
app.include_router(dmarc_router)
app.include_router(domains_router)


@app.get("/health")
async def health_check() -> dict[str, Any]:
    return {"status": "ok"}
