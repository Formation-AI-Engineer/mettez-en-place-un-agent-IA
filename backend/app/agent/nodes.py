"""Nœuds du graphe : des fonctions pures (état → mise à jour partielle) qui délèguent aux services.

Aucun nœud ne lève d'exception pour une panne externe : il l'ajoute à `erreurs` et le graphe
continue en mode dégradé. Seule une FEN invalide interrompt tout (InvalidFenError).
"""

import logging
from dataclasses import asdict

from langchain_core.messages import HumanMessage, SystemMessage

from app.agent.prompts import SYSTEM_PROMPT, build_user_prompt, fallback_explanation
from app.agent.state import AgentState
from app.core.config import get_settings
from app.services import lichess, retrieval, stockfish, youtube
from app.services.chess_utils import parse_fen, position_info
from app.services.llm import get_chat_model

logger = logging.getLogger(__name__)


def analyse_position(state: AgentState) -> AgentState:
    board = parse_fen(state["fen"])  # lève InvalidFenError : la seule erreur bloquante
    info = position_info(board)
    decision = f"analyse_position : trait {info.trait}, coup n° {info.numero_coup}" + (
        ", partie terminée" if info.partie_terminee else ""
    )
    logger.info(decision)
    return {
        "fen": info.fen,
        "trait": info.trait,
        "numero_coup": info.numero_coup,
        "partie_terminee": info.partie_terminee,
        "decisions": [decision],
    }


def coups_theoriques(state: AgentState) -> AgentState:
    try:
        result = lichess.get_theoretical_moves(state["fen"])
    except lichess.LichessError as exc:
        logger.warning("Lichess indisponible : %s", exc)
        decision = (
            f"coups_theoriques : Lichess indisponible ({type(exc).__name__}), traité comme hors théorie"
        )
        return {
            "ouverture": None,
            "coups_theoriques": [],
            "en_theorie": False,
            "erreurs": [f"lichess: {exc}"],
            "decisions": [decision],
        }
    nom = result.opening["name"] if result.opening else "ouverture non nommée"
    source = "cache" if result.from_cache else "Lichess"
    decision = (
        f"coups_theoriques : {nom}, {len(result.moves)} coup(s) ≥ {get_settings().lichess_min_games} parties "
        f"(source : {source}) → {'en théorie' if result.in_theory else 'hors théorie'}"
    )
    logger.info(decision)
    return {
        "ouverture": result.opening,
        "coups_theoriques": [asdict(m) for m in result.moves],
        "en_theorie": result.in_theory,
        "decisions": [decision],
    }


def evaluation_stockfish(state: AgentState) -> AgentState:
    try:
        ev = stockfish.evaluate(state["fen"])
    except stockfish.StockfishUnavailableError as exc:
        logger.warning("Stockfish indisponible : %s", exc)
        return {
            "evaluation": None,
            "erreurs": [f"stockfish: {exc}"],
            "decisions": ["evaluation_stockfish : moteur indisponible"],
        }
    score = f"mat en {ev.mate_in}" if ev.mate_in is not None else f"{ev.score_cp} cp"
    decision = f"evaluation_stockfish : profondeur {ev.depth}, {score}, meilleur coup {ev.best_move}"
    logger.info(decision)
    return {"evaluation": asdict(ev), "decisions": [decision]}


def contexte_rag(state: AgentState) -> AgentState:
    """Passages Wikichess pour la position : par FEN exacte, sinon par code ECO, sinon par similarité."""
    settings = get_settings()
    try:
        hits, mode = retrieval.context_for_position(
            state["fen"],
            state.get("ouverture"),
            max_passages=settings.rag_max_passages,
            min_score=settings.rag_min_score,
        )
    except Exception as exc:  # noqa: BLE001 - Milvus ou modèle indisponible : on rédige sans contexte
        logger.warning("contexte RAG indisponible : %s", exc)
        return {
            "contexte": [],
            "contexte_mode": "aucun",
            "erreurs": [f"rag: {type(exc).__name__}"],
            "decisions": [f"contexte_rag : indisponible ({type(exc).__name__}), rédaction sans contexte"],
        }
    if hits:
        articles = ", ".join(f"article {h.article_id} ({h.opening or h.eco})" for h in hits)
        decision = f"contexte_rag : {len(hits)} passage(s) trouvé(s) par {mode} → {articles}"
    else:
        decision = "contexte_rag : aucun passage Wikichess assez proche, rédaction sans contexte"
    logger.info(decision)
    contexte = [
        {
            "article_id": h.article_id,
            "opening": h.opening,
            "eco": h.eco,
            "line": h.line,
            "source_url": h.source_url,
            "text": h.text,
            "score": h.score,
            "mode": mode,
        }
        for h in hits
    ]
    return {"contexte": contexte, "contexte_mode": mode, "decisions": [decision]}


def videos(state: AgentState) -> AgentState:
    """Vidéos YouTube pour l'ouverture nommée par Lichess ; rien à chercher sans nom d'ouverture."""
    ouverture = state.get("ouverture") or {}
    nom = ouverture.get("name", "")
    if not nom:
        return {"videos": [], "decisions": ["videos : pas d'ouverture nommée, pas de recherche YouTube"]}
    try:
        result = youtube.get_videos(nom)
    except youtube.YouTubeError as exc:
        logger.warning("YouTube indisponible : %s", exc)
        return {
            "videos": [],
            "erreurs": [f"youtube: {exc}"],
            "decisions": [f"videos : YouTube indisponible ({type(exc).__name__}), pas de vidéo"],
        }
    source = "cache" if result.from_cache else "YouTube"
    decision = f"videos : {len(result.videos)} vidéo(s) pour « {nom} » (source : {source})"
    logger.info(decision)
    return {"videos": [asdict(v) for v in result.videos], "decisions": [decision]}


def redaction(state: AgentState) -> AgentState:
    messages = [SystemMessage(content=SYSTEM_PROMPT), HumanMessage(content=build_user_prompt(state))]
    try:
        reply = get_chat_model().invoke(messages)
        texte = reply.content if isinstance(reply.content, str) else str(reply.content)
        if not texte.strip():
            raise ValueError("réponse vide")
        settings = get_settings()
        decision = f"redaction : LLM {settings.llm_provider}/{settings.llm_model}"
        logger.info(decision)
        return {"explication": texte.strip(), "explication_source": "llm", "decisions": [decision]}
    except Exception as exc:  # noqa: BLE001 - quota, réseau, clé : on répond quand même
        logger.warning("LLM indisponible : %s", exc)
        return {
            "explication": fallback_explanation(state),
            "explication_source": "modele",
            "erreurs": [f"llm: {type(exc).__name__}"],
            "decisions": [f"redaction : LLM indisponible ({type(exc).__name__}), texte de secours"],
        }


# --- Arêtes conditionnelles -------------------------------------------------


def apres_analyse(state: AgentState) -> str:
    """Partie terminée : rien à chercher, on rédige directement."""
    return "redaction" if state.get("partie_terminee") else "coups_theoriques"


def apres_theorie(state: AgentState) -> list[str]:
    """En théorie : article Wikichess ; sinon : Stockfish. Dans les deux cas, les vidéos en parallèle.

    Renvoyer une liste déclenche deux nœuds dans le même pas ; `redaction` attend qu'ils aient tous fini.
    """
    return ["contexte_rag" if state.get("en_theorie") else "evaluation_stockfish", "videos"]
