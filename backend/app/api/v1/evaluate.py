from fastapi import APIRouter, Query
from pydantic import BaseModel

from app.api.v1.fen import FEN_PATH, fen_from_path
from app.services import stockfish

router = APIRouter()


class EvaluationResponse(BaseModel):
    fen: str
    depth: int
    score_cp: int | None
    mate_in: int | None
    best_move: str | None
    best_move_uci: str | None
    pv: list[str]
    game_over: bool


@router.get("/evaluate/{fen:path}", response_model=EvaluationResponse, summary="Évaluation Stockfish")
def evaluate_position(
    fen: str = FEN_PATH,
    depth: int | None = Query(
        None, ge=1, le=30, description="Profondeur d'analyse (défaut : STOCKFISH_DEPTH)"
    ),
) -> EvaluationResponse:
    """Score en centipions (point de vue des Blancs) ou mat en N, meilleur coup et variante principale.

    Route synchrone : Stockfish tourne dans le threadpool, l'API reste réactive.
    Erreurs : 422 FEN invalide, 503 Stockfish indisponible.
    """
    return EvaluationResponse(**stockfish.evaluate(fen_from_path(fen), depth=depth).__dict__)
