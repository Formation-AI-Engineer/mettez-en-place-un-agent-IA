"""Assemblage du graphe LangGraph de l'agent.

START → analyse_position ─┬─ partie terminée ───────────────────────────────────┐
                          └─ sinon → coups_theoriques ─┬─ en théorie → contexte_rag ─┤
                                                       └─ sinon → evaluation_stockfish ─┤
                                                                                        ▼
                                                                                   redaction → END
"""

from functools import lru_cache

from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph

from app.agent import nodes
from app.agent.state import AgentState


def build_graph() -> CompiledStateGraph:
    graph = StateGraph(AgentState)
    graph.add_node("analyse_position", nodes.analyse_position)
    graph.add_node("coups_theoriques", nodes.coups_theoriques)
    graph.add_node("contexte_rag", nodes.contexte_rag)
    graph.add_node("evaluation_stockfish", nodes.evaluation_stockfish)
    graph.add_node("redaction", nodes.redaction)

    graph.add_edge(START, "analyse_position")
    graph.add_conditional_edges(
        "analyse_position",
        nodes.apres_analyse,
        {"coups_theoriques": "coups_theoriques", "redaction": "redaction"},
    )
    graph.add_conditional_edges(
        "coups_theoriques",
        nodes.apres_theorie,
        {"contexte_rag": "contexte_rag", "evaluation_stockfish": "evaluation_stockfish"},
    )
    graph.add_edge("contexte_rag", "redaction")
    graph.add_edge("evaluation_stockfish", "redaction")
    graph.add_edge("redaction", END)
    return graph.compile()


@lru_cache
def get_graph() -> CompiledStateGraph:
    return build_graph()


def run_agent(fen: str) -> AgentState:
    """Exécute l'agent sur une position. Lève InvalidFenError si la FEN est invalide."""
    return get_graph().invoke({"fen": fen, "erreurs": [], "decisions": []})
