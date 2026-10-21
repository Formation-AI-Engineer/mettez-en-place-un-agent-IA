"""Traduction des exceptions métier en réponses HTTP, enregistrée une fois dans main.py.

Les routes restent minces : elles appellent un service et laissent remonter ses exceptions.
- FEN invalide → 422 (donnée d'entrée incorrecte)
- service externe indisponible (Lichess, Stockfish, Milvus, YouTube) → 503, avec Retry-After quand Lichess
  limite le débit
"""

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.services.chess_utils import InvalidFenError
from app.services.lichess import LichessError, LichessRateLimited
from app.services.stockfish import StockfishUnavailableError
from app.services.vector_store import VectorStoreUnavailableError
from app.services.youtube import YouTubeError


def _json(status: int, detail: str, headers: dict[str, str] | None = None) -> JSONResponse:
    return JSONResponse(status_code=status, content={"detail": detail}, headers=headers)


async def invalid_fen_handler(_: Request, exc: InvalidFenError) -> JSONResponse:
    return _json(422, str(exc))


async def lichess_handler(_: Request, exc: LichessError) -> JSONResponse:
    headers = {"Retry-After": "60"} if isinstance(exc, LichessRateLimited) else None
    return _json(503, f"Lichess indisponible : {exc}", headers)


async def stockfish_handler(_: Request, exc: StockfishUnavailableError) -> JSONResponse:
    return _json(503, f"Stockfish indisponible : {exc}")


async def vector_store_handler(_: Request, exc: VectorStoreUnavailableError) -> JSONResponse:
    return _json(503, f"Milvus indisponible : {exc}")


async def youtube_handler(_: Request, exc: YouTubeError) -> JSONResponse:
    return _json(503, f"YouTube indisponible : {exc}")


def register_exception_handlers(app: FastAPI) -> None:
    app.add_exception_handler(InvalidFenError, invalid_fen_handler)
    app.add_exception_handler(LichessError, lichess_handler)
    app.add_exception_handler(StockfishUnavailableError, stockfish_handler)
    app.add_exception_handler(VectorStoreUnavailableError, vector_store_handler)
    app.add_exception_handler(YouTubeError, youtube_handler)
