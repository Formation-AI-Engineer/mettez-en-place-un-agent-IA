"""Recherche de passages Wikichess : question en texte → vecteur → Milvus.

Deux usages :
- `search_passages(question)` : recherche vectorielle libre (route /vector-search) ;
- `context_for_position(fen, opening)` : les passages à donner au LLM pour une position (nœud `contexte_rag`),
  en trois paliers : position exacte (FEN), même code ECO, puis similarité sur le nom de l'ouverture.

Les modules `embeddings` et `vector_store` sont appelés par leur nom de module pour rester remplaçables
dans les tests.
"""

import logging

from app.services import embeddings, vector_store
from app.services.vector_store import SearchHit

logger = logging.getLogger(__name__)
DEFAULT_LIMIT = 5


def search_passages(
    question: str, *, limit: int = DEFAULT_LIMIT, opening: str | None = None
) -> list[SearchHit]:
    """Les `limit` passages les plus proches de la question, filtrés sur une ouverture si demandé."""
    vector = embeddings.get_embedder().embed_queries([question.strip()])[0]
    hits = vector_store.get_vector_store().search(vector, limit=limit, opening=opening)
    logger.info(
        "vector-search %r (opening=%s) → %d passage(s), meilleur score %s",
        question[:60],
        opening,
        len(hits),
        hits[0].score if hits else None,
    )
    return hits


def find_by_fen(fen: str) -> list[SearchHit]:
    """Les chunks de l'article dont la position est exactement `fen` (liste vide sinon)."""
    return vector_store.get_vector_store().find_by_fen(fen)


def context_for_position(
    fen: str, opening: dict[str, str] | None, *, max_passages: int, min_score: float
) -> tuple[list[SearchHit], str]:
    """Passages Wikichess pertinents pour une position, et le palier qui les a trouvés.

    1. `fen` : l'article décrit exactement cette position (le plus sûr) ;
    2. `eco` : articles de la même famille d'ouverture (code ECO fourni par Lichess) ;
    3. `vectoriel` : similarité entre le nom anglais de l'ouverture et les passages, score ≥ `min_score`
       et même volume ECO (même lettre : A flancs, B 1.e4 semi-ouvertes, C 1.e4 e5 et française, D 1.d4 d5,
       E indiennes), car les scores entre ouvertures différentes sont trop serrés pour s'y fier seuls ;
    4. `aucun` : rien d'assez proche, le LLM se passe de contexte.
    Au plus un chunk par article, `max_passages` au total.
    """
    store = vector_store.get_vector_store()
    hits = _one_per_article(store.find_by_fen(fen))
    if hits:
        return hits[:max_passages], "fen"

    eco = (opening or {}).get("eco") or ""
    name = (opening or {}).get("name") or ""
    hits = _one_per_article(store.find_by_eco(eco)) if eco else []
    if hits:
        return hits[:max_passages], "eco"

    if name:
        vector = embeddings.get_embedder().embed_queries([name])[0]
        candidats = _one_per_article(store.search(vector, limit=max_passages * 2))
        hits = [h for h in candidats if h.score >= min_score and _same_volume(h.eco, eco)]
        if hits:
            return hits[:max_passages], "vectoriel"
    return [], "aucun"


def _same_volume(eco_a: str, eco_b: str) -> bool:
    """Même volume ECO (première lettre) ; vrai si l'un des deux codes est inconnu."""
    return not eco_a or not eco_b or eco_a[0].upper() == eco_b[0].upper()


def _one_per_article(hits: list[SearchHit]) -> list[SearchHit]:
    seen: set[int] = set()
    out = []
    for h in hits:
        if h.article_id not in seen:
            seen.add(h.article_id)
            out.append(h)
    return out
