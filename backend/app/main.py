from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.auth import router as auth_router
from app.api.projects import router as projects_router
from app.api.risk_import import router as risk_import_router
from app.api.risk_import import router as risk_import_router
from app.core.config import settings

app = FastAPI(
    title="AI-Driven Security Risk Management API",
    version="0.1.0",
    description="Human-supervised project security risk management API.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(projects_router)
app.include_router(risk_import_router)
app.include_router(risk_import_router)


@app.get("/health", tags=["health"])
def health_check() -> dict[str, str]:
    """Return a basic liveness response; database readiness is added later."""
    return {"status": "ok"}
