"""Nœuds du graphe : des fonctions pures (état → mise à jour partielle) qui délèguent aux services.

Aucun nœud ne lève d'exception pour une panne externe : il l'ajoute à `erreurs` et le graphe
continue en mode dégradé. Seule une FEN invalide interrompt tout (InvalidFenError).
"""

import logging
from dataclasses import asdict

from langchain_core.messages import HumanMessage, SystemMessage

from app.agent.prompts import SYSTEM_PROMPT, build_user_prompt, fallback_explanation
from app.agent.state import AgentState
from app.services import lichess, stockfish
from app.services.chess_utils import parse_fen, position_info
from app.services.llm import get_chat_model

logger = logging.getLogger(__name__)


def analyse_position(state: AgentState) -> AgentState:
    board = parse_fen(state["fen"])  # lève InvalidFenError : la seule erreur bloquante
    info = position_info(board)
    return {
        "fen": info.fen,
        "trait": info.trait,
        "numero_coup": info.numero_coup,
        "partie_terminee": info.partie_terminee,
    }


def coups_theoriques(state: AgentState) -> AgentState:
    try:
        result = lichess.get_theoretical_moves(state["fen"])
    except lichess.LichessError as exc:
        logger.warning("Lichess indisponible : %s", exc)
        return {
            "ouverture": None,
            "coups_theoriques": [],
            "en_theorie": False,
            "erreurs": [f"lichess: {exc}"],
        }
    return {
        "ouverture": result.opening,
        "coups_theoriques": [asdict(m) for m in result.moves],
        "en_theorie": result.in_theory,
    }


def evaluation_stockfish(state: AgentState) -> AgentState:
    try:
        ev = stockfish.evaluate(state["fen"])
    except stockfish.StockfishUnavailableError as exc:
        logger.warning("Stockfish indisponible : %s", exc)
        return {"evaluation": None, "erreurs": [f"stockfish: {exc}"]}
    return {"evaluation": asdict(ev)}


def redaction(state: AgentState) -> AgentState:
    messages = [SystemMessage(content=SYSTEM_PROMPT), HumanMessage(content=build_user_prompt(state))]
    try:
        reply = get_chat_model().invoke(messages)
        texte = reply.content if isinstance(reply.content, str) else str(reply.content)
        if not texte.strip():
            raise ValueError("réponse vide")
        return {"explication": texte.strip(), "explication_source": "llm"}
    except Exception as exc:  # noqa: BLE001 - quota, réseau, clé : on répond quand même
        logger.warning("LLM indisponible : %s", exc)
        return {
            "explication": fallback_explanation(state),
            "explication_source": "modele",
            "erreurs": [f"llm: {type(exc).__name__}"],
        }


# --- Arêtes conditionnelles -------------------------------------------------


def apres_analyse(state: AgentState) -> str:
    """Partie terminée : rien à chercher, on rédige directement."""
    return "redaction" if state.get("partie_terminee") else "coups_theoriques"


def apres_theorie(state: AgentState) -> str:
    """En théorie : on explique les coups des maîtres. Sinon : on demande à Stockfish."""
    return "redaction" if state.get("en_theorie") else "evaluation_stockfish"
