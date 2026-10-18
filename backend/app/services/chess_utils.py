"""Utilitaires autour de python-chess : validation des FEN et conversions de coups.

Toute la logique "échecs" passe par ici pour que les routes et les nœuds du graphe
n'aient jamais à manipuler python-chess directement.
"""

from dataclasses import dataclass

import chess


class InvalidFenError(ValueError):
    """FEN mal formée ou position illégale (ex. : un camp sans roi)."""


@dataclass(frozen=True)
class PositionInfo:
    fen: str  # FEN normalisée par python-chess
    trait: str  # "white" | "black"
    numero_coup: int  # numéro du coup complet (1 au début de la partie)
    demi_coups: int  # nombre de demi-coups joués depuis le début (0 au départ)
    coups_legaux: int
    echec: bool
    partie_terminee: bool  # mat, pat, matériel insuffisant...


def parse_fen(fen: str) -> chess.Board:
    """Construit un échiquier depuis une FEN, ou lève InvalidFenError.

    python-chess est tolérant : une FEN réduite à la disposition des pièces est acceptée
    (trait aux Blancs, roques et compteurs par défaut). En revanche il accepte aussi des
    positions illégales (roi absent, pion sur la dernière rangée...) : `is_valid()` les rejette.
    """
    try:
        board = chess.Board(fen.strip())
    except ValueError as exc:
        raise InvalidFenError(f"FEN invalide : {exc}") from exc
    if not board.is_valid():
        raise InvalidFenError(f"position illégale (statut python-chess : {board.status()!r})")
    return board


def position_info(board: chess.Board) -> PositionInfo:
    return PositionInfo(
        fen=board.fen(),
        trait="white" if board.turn == chess.WHITE else "black",
        numero_coup=board.fullmove_number,
        demi_coups=board.ply(),
        coups_legaux=board.legal_moves.count(),
        echec=board.is_check(),
        partie_terminee=board.is_game_over(),
    )


def uci_to_san(board: chess.Board, uci: str) -> str:
    """Convertit un coup UCI ("g1f3") en notation algébrique lisible ("Nf3") pour la position donnée."""
    try:
        move = chess.Move.from_uci(uci)
    except ValueError as exc:
        raise ValueError(f"coup UCI invalide : {uci!r}") from exc
    if move not in board.legal_moves:
        raise ValueError(f"coup illégal dans cette position : {uci!r}")
    return board.san(move)


def line_to_san(board: chess.Board, moves: list[chess.Move]) -> list[str]:
    """Convertit une suite de coups (variante Stockfish) en SAN, sans modifier l'échiquier reçu."""
    scratch = board.copy()
    sans: list[str] = []
    for move in moves:
        sans.append(scratch.san(move))
        scratch.push(move)
    return sans
