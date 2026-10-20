"""Lecture d'une FEN passée dans le chemin d'une URL.

Une FEN contient des `/` et des espaces. La route est déclarée `{fen:path}` pour que FastAPI
capture les `/`. Les espaces arrivent encodés (`%20`) et sont décodés par Starlette ; on accepte
aussi la convention Lichess `_` à la place des espaces, plus pratique à taper dans un navigateur :
    /api/v1/moves/rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR_b_KQkq_-_0_1
"""

from fastapi import Path

FEN_PATH = Path(
    ...,
    description="Position FEN. Espaces encodés en %20 ou remplacés par des underscores.",
    examples=["rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR b KQkq e3 0 1"],
)


def fen_from_path(raw: str) -> str:
    return raw.replace("_", " ").strip()
