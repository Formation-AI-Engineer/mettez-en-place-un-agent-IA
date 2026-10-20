"""Client de l'opening explorer Lichess (base des parties de maîtres).

Pour une position (FEN), Lichess renvoie les coups joués par les maîtres avec leurs
statistiques et le nom de l'ouverture. C'est la "théorie" de l'agent.

Contraintes de l'API :
- jeton personnel obligatoire depuis 2026 (401 sinon) ;
- limite de requêtes : un 429 demande d'attendre 60 s ;
d'où le cache MongoDB par FEN (voir services.cache).
"""

from dataclasses import dataclass, field
from typing import Any

import httpx

from app.core.config import get_settings
from app.services.cache import get_cached, set_cached
from app.services.chess_utils import parse_fen

CACHE_COLLECTION = "lichess_cache"


class LichessError(RuntimeError):
    """Lichess injoignable, en erreur ou réponse inattendue."""


class LichessRateLimited(LichessError):
    """429 : trop de requêtes, réessayer plus tard (Lichess demande 60 s)."""


class LichessUnauthorized(LichessError):
    """401 : jeton absent ou invalide (LICHESS_API_TOKEN)."""


@dataclass(frozen=True)
class TheoreticalMove:
    san: str
    uci: str
    games: int
    white_rate: float  # part de victoires des Blancs, 0..1
    draw_rate: float
    black_rate: float


@dataclass(frozen=True)
class OpeningMoves:
    fen: str
    opening: dict[str, str] | None  # {"eco": "C50", "name": "Italian Game"} si Lichess reconnaît l'ouverture
    total_games: int
    moves: list[TheoreticalMove] = field(default_factory=list)
    in_theory: bool = False
    from_cache: bool = False


def _rates(white: int, draws: int, black: int) -> tuple[float, float, float]:
    total = white + draws + black
    if total == 0:
        return 0.0, 0.0, 0.0
    return round(white / total, 3), round(draws / total, 3), round(black / total, 3)


def _parse(fen: str, data: dict[str, Any], min_games: int, from_cache: bool) -> OpeningMoves:
    moves = []
    for m in data.get("moves", []):
        games = m.get("white", 0) + m.get("draws", 0) + m.get("black", 0)
        if games < min_games:
            continue
        w, d, b = _rates(m.get("white", 0), m.get("draws", 0), m.get("black", 0))
        moves.append(
            TheoreticalMove(san=m["san"], uci=m["uci"], games=games, white_rate=w, draw_rate=d, black_rate=b)
        )
    opening = data.get("opening") or None
    if opening:
        opening = {"eco": opening.get("eco", ""), "name": opening.get("name", "")}
    total = data.get("white", 0) + data.get("draws", 0) + data.get("black", 0)
    return OpeningMoves(
        fen=fen, opening=opening, total_games=total, moves=moves, in_theory=bool(moves), from_cache=from_cache
    )


def fetch_masters(fen: str, client: httpx.Client | None = None) -> dict[str, Any]:
    """Appel HTTP brut à /masters. Lève LichessUnauthorized, LichessRateLimited ou LichessError."""
    settings = get_settings()
    headers = {"User-Agent": f"{settings.app_name}/0.1"}
    if settings.lichess_api_token:
        headers["Authorization"] = f"Bearer {settings.lichess_api_token}"
    params = {"fen": fen, "moves": settings.lichess_max_moves, "topGames": 0}
    own_client = client is None
    client = client or httpx.Client(timeout=settings.lichess_timeout)
    try:
        response = client.get(f"{settings.lichess_explorer_url}/masters", params=params, headers=headers)
    except httpx.HTTPError as exc:  # timeout, DNS, connexion refusée...
        raise LichessError(f"Lichess injoignable : {type(exc).__name__}") from exc
    finally:
        if own_client:
            client.close()

    if response.status_code == 401:
        raise LichessUnauthorized("jeton Lichess absent ou invalide (LICHESS_API_TOKEN)")
    if response.status_code == 429:
        raise LichessRateLimited("limite de requêtes Lichess atteinte, réessayer dans 60 s")
    if response.status_code != 200:
        raise LichessError(f"Lichess a répondu {response.status_code}")
    try:
        return response.json()
    except ValueError as exc:
        raise LichessError("réponse Lichess illisible") from exc


def get_theoretical_moves(
    fen: str, *, min_games: int | None = None, use_cache: bool = True, client: httpx.Client | None = None
) -> OpeningMoves:
    """Coups théoriques pour une position, via le cache MongoDB puis Lichess.

    Lève InvalidFenError (FEN) ou une LichessError (réseau, 401, 429).
    """
    settings = get_settings()
    min_games = settings.lichess_min_games if min_games is None else min_games
    fen = parse_fen(fen).fen()  # FEN normalisée : même clé de cache pour des écritures équivalentes

    if use_cache:
        cached = get_cached(CACHE_COLLECTION, fen)
        if cached is not None:
            return _parse(fen, cached, min_games, from_cache=True)

    data = fetch_masters(fen, client=client)
    if use_cache:
        set_cached(CACHE_COLLECTION, fen, data)
    return _parse(fen, data, min_games, from_cache=False)
