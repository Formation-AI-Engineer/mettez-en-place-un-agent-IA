from fastapi import APIRouter
from pydantic import BaseModel

from app.core.config import get_settings
from app.core.health import check_milvus, check_mongo, check_stockfish

router = APIRouter()


class HealthResponse(BaseModel):
    status: str
    app: str
    env: str
    services: dict[str, str]


@router.get("/healthcheck", response_model=HealthResponse)
def healthcheck() -> HealthResponse:
    """Vérifie que l'API répond et que les services voisins sont joignables.

    Route synchrone volontairement : FastAPI l'exécute dans un threadpool,
    les clients Mongo/Milvus (bloquants) ne gèlent donc pas la boucle asyncio.
    """
    settings = get_settings()
    services = {
        "mongodb": check_mongo(),
        "milvus": check_milvus(),
        "stockfish": check_stockfish(),
    }
    status = "ok" if all(v == "up" for v in services.values()) else "degraded"
    return HealthResponse(status=status, app=settings.app_name, env=settings.app_env, services=services)
