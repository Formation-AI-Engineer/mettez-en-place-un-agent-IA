from fastapi import APIRouter

from app.api.v1 import healthcheck

router = APIRouter()
router.include_router(healthcheck.router, tags=["health"])
