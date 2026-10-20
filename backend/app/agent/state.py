"""État partagé du graphe LangGraph.

Chaque nœud lit l'état et renvoie uniquement les champs qu'il met à jour ; LangGraph fusionne.
`erreurs` est une liste cumulative (reducer `operator.add`) : un nœud y ajoute, il n'écrase pas.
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

    # Étapes 3 et 4
    contexte: list[str]
    videos: list[dict[str, Any]]

    # redaction (LLM)
    explication: str
    explication_source: str  # "llm" | "modele" (texte de secours sans LLM)

    erreurs: Annotated[list[str], operator.add]
