from fastapi import APIRouter

from app.api.v1 import agent, evaluate, healthcheck, moves, vector_search, videos

router = APIRouter()
router.include_router(healthcheck.router, tags=["health"])
router.include_router(moves.router, tags=["chess"])
router.include_router(evaluate.router, tags=["chess"])
router.include_router(vector_search.router, tags=["rag"])
router.include_router(videos.router, tags=["videos"])
router.include_router(agent.router, tags=["agent"])
