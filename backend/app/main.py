from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.errors import register_exception_handlers
from app.api.v1.router import router as api_v1_router
from app.core.config import get_settings
from app.core.logging import configure_logging

settings = get_settings()
configure_logging()

app = FastAPI(
    title=settings.app_name,
    description="Agent IA d'aide à l'apprentissage des ouvertures d'échecs (POC FFE).",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_v1_router, prefix=settings.api_prefix)
register_exception_handlers(app)


@app.get("/", include_in_schema=False)
def root() -> dict[str, str]:
    return {"message": "Hello World", "docs": "/docs", "healthcheck": f"{settings.api_prefix}/healthcheck"}
