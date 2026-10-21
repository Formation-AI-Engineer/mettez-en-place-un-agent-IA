"""Recherche de passages Wikichess : question en texte → vecteur → Milvus.

Deux entrées :
- `search_passages(question)` : recherche vectorielle libre (route /vector-search) ;
- `find_by_fen(fen)` : l'article qui décrit exactement une position, sans embedding (nœud RAG du graphe).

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
