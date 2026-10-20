"""Évaluation d'une position par Stockfish, piloté via python-chess (protocole UCI).

Le moteur est un sous-processus lancé à la demande puis arrêté : pas d'état partagé,
pas de fuite si une requête est interrompue. Fonction synchrone : à appeler depuis
une route `def` (threadpool FastAPI) ou via `asyncio.to_thread` depuis du code async.
"""

from dataclasses import dataclass, field

import chess
import chess.engine

from app.core.config import get_settings
from app.services.chess_utils import line_to_san, parse_fen


class StockfishUnavailableError(RuntimeError):
    """Binaire introuvable ou moteur qui ne répond pas."""


@dataclass(frozen=True)
class Evaluation:
    fen: str
    depth: int
    score_cp: int | None  # centipions, point de vue des Blancs (convention Lichess) ; None si mat
    mate_in: int | None  # > 0 : les Blancs matent en N coups, < 0 : les Noirs ; 0 : position déjà matée
    best_move: str | None  # SAN, None si la partie est terminée
    best_move_uci: str | None
    pv: list[str] = field(default_factory=list)  # variante principale en SAN
    game_over: bool = False


def evaluate(fen: str, depth: int | None = None, engine_path: str | None = None) -> Evaluation:
    """Analyse une position et renvoie score, meilleur coup et variante principale.

    Lève InvalidFenError (FEN) ou StockfishUnavailableError (moteur).
    """
    settings = get_settings()
    depth = depth or settings.stockfish_depth
    engine_path = engine_path or settings.stockfish_path
    board = parse_fen(fen)

    if board.is_game_over():
        return Evaluation(
            fen=board.fen(),
            depth=0,
            score_cp=None if board.is_checkmate() else 0,
            mate_in=0 if board.is_checkmate() else None,
            best_move=None,
            best_move_uci=None,
            game_over=True,
        )

    try:
        with chess.engine.SimpleEngine.popen_uci(engine_path) as engine:
            info = engine.analyse(board, chess.engine.Limit(depth=depth))
    except (FileNotFoundError, PermissionError, chess.engine.EngineError) as exc:
        raise StockfishUnavailableError(f"Stockfish indisponible ({engine_path}) : {exc}") from exc

    score = info["score"].white()  # toujours du point de vue des Blancs
    pv_moves: list[chess.Move] = list(info.get("pv", []))
    pv_san = line_to_san(board, pv_moves)

    return Evaluation(
        fen=board.fen(),
        depth=info.get("depth", depth),
        score_cp=score.score(),  # None quand un mat est annoncé
        mate_in=score.mate(),
        best_move=pv_san[0] if pv_san else None,
        best_move_uci=pv_moves[0].uci() if pv_moves else None,
        pv=pv_san,
    )
