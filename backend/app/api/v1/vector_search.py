from fastapi import APIRouter, Query
from pydantic import BaseModel

from app.services import retrieval

router = APIRouter()


class PassageOut(BaseModel):
    score: float
    text: str
    opening: str
    eco: str
    line: str
    fen: str
    article_id: int
    chunk_index: int
    source_url: str


class VectorSearchResponse(BaseModel):
    query: str
    opening: str | None
    count: int
    results: list[PassageOut]


@router.get("/vector-search", response_model=VectorSearchResponse, summary="Passages Wikichess (Milvus)")
def vector_search(
    q: str = Query(min_length=2, max_length=500, description="question en texte libre (français ou anglais)"),
    opening: str | None = Query(None, max_length=100, description="filtre : sous-chaîne du nom d'ouverture"),
    limit: int = Query(retrieval.DEFAULT_LIMIT, ge=1, le=20),
) -> VectorSearchResponse:
    """Recherche sémantique dans les articles Wikichess indexés dans Milvus.

    La question est vectorisée avec le même modèle que les passages ; le score est la similarité cosinus
    (1 = identique). Les textes étant en anglais, une question en anglais donne de meilleurs résultats.
    Erreur 503 si Milvus est indisponible.
    """
    hits = retrieval.search_passages(q, limit=limit, opening=opening)
    return VectorSearchResponse(
        query=q,
        opening=opening,
        count=len(hits),
        results=[PassageOut(**h.__dict__) for h in hits],
    )
