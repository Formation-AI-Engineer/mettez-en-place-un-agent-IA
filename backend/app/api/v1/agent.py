from typing import Any

from fastapi import APIRouter
from pydantic import BaseModel, Field

from app.agent.graph import run_agent

router = APIRouter()


class AnalyzeRequest(BaseModel):
    fen: str = Field(..., examples=["rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR b KQkq e3 0 1"])


class AnalyzeResponse(BaseModel):
    fen: str
    trait: str
    numero_coup: int
    partie_terminee: bool
    ouverture: dict[str, str] | None = None
    coups_theoriques: list[dict[str, Any]] = []
    en_theorie: bool | None = None
    evaluation: dict[str, Any] | None = None
    contexte: list[dict[str, Any]] = []  # passages Wikichess (texte, ouverture, ligne, URL source)
    contexte_mode: str | None = None  # fen | eco | vectoriel | aucun
    videos: list[dict[str, Any]] = []
    explication: str
    explication_source: str
    erreurs: list[str] = []
    decisions: list[str] = []  # chemin suivi par le graphe, lisible (démo, débogage)


@router.post("/agent/analyze", response_model=AnalyzeResponse, summary="Analyse complète par l'agent")
def analyze(body: AnalyzeRequest) -> AnalyzeResponse:
    """Exécute le graphe : coups théoriques (Lichess) ou évaluation (Stockfish), puis explication (LLM).

    Toujours 200 si la FEN est valide : les pannes externes sont consignées dans `erreurs`
    et `explication_source` vaut `modele` quand le LLM n'a pas pu répondre. 422 si FEN invalide.
    """
    return AnalyzeResponse(**run_agent(body.fen))
