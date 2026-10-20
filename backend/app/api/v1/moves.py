from fastapi import APIRouter
from pydantic import BaseModel

from app.api.v1.fen import FEN_PATH, fen_from_path
from app.services import lichess

router = APIRouter()


class TheoreticalMoveOut(BaseModel):
    san: str
    uci: str
    games: int
    white_rate: float
    draw_rate: float
    black_rate: float


class MovesResponse(BaseModel):
    fen: str
    opening: dict[str, str] | None
    total_games: int
    in_theory: bool
    moves: list[TheoreticalMoveOut]
    from_cache: bool


@router.get("/moves/{fen:path}", response_model=MovesResponse, summary="Coups théoriques (Lichess)")
def moves(fen: str = FEN_PATH) -> MovesResponse:
    """Coups joués par les maîtres dans cette position, avec leurs statistiques.

    `in_theory` est faux quand aucun coup n'atteint le seuil `LICHESS_MIN_GAMES` : la position est
    sortie de la théorie. Erreurs : 422 FEN invalide, 503 Lichess indisponible (Retry-After si 429).
    """
    result = lichess.get_theoretical_moves(fen_from_path(fen))
    return MovesResponse(
        fen=result.fen,
        opening=result.opening,
        total_games=result.total_games,
        in_theory=result.in_theory,
        moves=[TheoreticalMoveOut(**m.__dict__) for m in result.moves],
        from_cache=result.from_cache,
    )
