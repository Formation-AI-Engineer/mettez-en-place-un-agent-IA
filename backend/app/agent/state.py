"""État partagé du graphe LangGraph.

Chaque nœud lit l'état et renvoie uniquement les champs qu'il met à jour ; LangGraph fusionne.
`erreurs` et `decisions` sont des listes cumulatives (reducer `operator.add`) : un nœud y ajoute,
il n'écrase pas. `decisions` journalise le chemin suivi et pourquoi (démo, débogage).
"""

import operator
from typing import Annotated, Any, TypedDict


class AgentState(TypedDict, total=False):
    # Entrée
    fen: str

    # analyse_position
    trait: str  # "white" | "black"
    numero_coup: int
    partie_terminee: bool

    # coups_theoriques (Lichess)
    ouverture: dict[str, str] | None  # {"eco": ..., "name": ...}
    coups_theoriques: list[dict[str, Any]]
    en_theorie: bool

    # evaluation_stockfish
    evaluation: dict[str, Any] | None

    # contexte_rag (Wikichess dans Milvus)
    contexte: list[dict[str, Any]]  # passages : article_id, opening, eco, line, source_url, text, score, mode
    contexte_mode: str  # "fen" | "eco" | "vectoriel" | "aucun"

    # videos (YouTube), en parallèle du RAG ou de Stockfish
    videos: list[
        dict[str, Any]
    ]  # video_id, title, channel, url, embed_url, thumbnail, duration_seconds, views

    # redaction (LLM)
    explication: str
    explication_source: str  # "llm" | "modele" (texte de secours sans LLM)

    erreurs: Annotated[list[str], operator.add]
    decisions: Annotated[list[str], operator.add]  # trace lisible du chemin suivi, renvoyée au client
