"""Route /vector-search avec un service de recherche factice, plus un test réel si l'index est rempli."""

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.services import retrieval
from app.services.vector_store import SearchHit, VectorStoreUnavailableError

client = TestClient(app)


def hit(article_id, score, opening="Italian Game", text="The Italian Game is..."):
    return SearchHit(
        score=score,
        text=text,
        opening=opening,
        eco="C50",
        article_id=article_id,
        chunk_index=0,
        position_after="Bc4",
        source_url=f"https://ficgs.com/wikichess_{article_id}.html",
        line="1. e4 e5 2. Nf3 Nc6 3. Bc4",
        fen="r1bqkbnr/pppp1ppp/2n5/4p3/2B1P3/5N2/PPPP1PPP/RNBQK2R b KQkq - 3 3",
    )


def test_vector_search_ok(monkeypatch):
    appels = {}

    def faux(question, *, limit, opening):
        appels.update(question=question, limit=limit, opening=opening)
        return [hit(45, 0.83), hit(11, 0.79, "King's pawn game")]

    monkeypatch.setattr(retrieval, "search_passages", faux)
    r = client.get("/api/v1/vector-search", params={"q": "Italian Game", "limit": 2})
    assert r.status_code == 200
    body = r.json()
    assert appels == {"question": "Italian Game", "limit": 2, "opening": None}
    assert body["query"] == "Italian Game" and body["count"] == 2
    assert [p["article_id"] for p in body["results"]] == [45, 11]
    assert body["results"][0]["line"] == "1. e4 e5 2. Nf3 Nc6 3. Bc4"
    assert body["results"][0]["source_url"].endswith("wikichess_45.html")


def test_vector_search_filtre_ouverture(monkeypatch):
    monkeypatch.setattr(
        retrieval, "search_passages", lambda q, *, limit, opening: [hit(3, 0.8, "Sicilian defense")]
    )
    r = client.get("/api/v1/vector-search", params={"q": "plan des Noirs", "opening": "sicilian"})
    assert r.status_code == 200
    assert r.json()["opening"] == "sicilian"
    assert r.json()["results"][0]["opening"] == "Sicilian defense"


def test_vector_search_aucun_resultat(monkeypatch):
    monkeypatch.setattr(retrieval, "search_passages", lambda q, *, limit, opening: [])
    r = client.get("/api/v1/vector-search", params={"q": "ouverture inconnue"})
    assert r.status_code == 200 and r.json() == {
        "query": "ouverture inconnue",
        "opening": None,
        "count": 0,
        "results": [],
    }


@pytest.mark.parametrize("params", [{}, {"q": "a"}, {"q": "ok", "limit": 0}, {"q": "ok", "limit": 21}])
def test_vector_search_parametres_invalides(params):
    assert client.get("/api/v1/vector-search", params=params).status_code == 422


def test_vector_search_milvus_indisponible(monkeypatch):
    def panne(q, *, limit, opening):
        raise VectorStoreUnavailableError("connexion refusée")

    monkeypatch.setattr(retrieval, "search_passages", panne)
    r = client.get("/api/v1/vector-search", params={"q": "Italian Game"})
    assert r.status_code == 503 and "Milvus" in r.json()["detail"]


# --- réel : Milvus + modèle, seulement si l'index contient des pages ingérées -----------------


def _index_rempli() -> bool:
    try:
        from app.services.vector_store import get_vector_store

        return get_vector_store().count() > 0
    except Exception:  # noqa: BLE001
        return False


@pytest.mark.skipif(not _index_rempli(), reason="index Milvus vide (lancer scripts/ingest_wikichess.py)")
def test_vector_search_reel_italienne():
    r = client.get("/api/v1/vector-search", params={"q": "Italian Game", "limit": 3})
    assert r.status_code == 200
    body = r.json()
    assert body["count"] == 3 and 0 < body["results"][0]["score"] <= 1
    assert body["results"][0]["eco"] == "C50"  # article 45, l'Italienne
