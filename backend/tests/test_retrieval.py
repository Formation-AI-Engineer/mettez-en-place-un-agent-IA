"""Service retrieval avec embedder et vector store factices (aucun modèle, aucun Milvus)."""

import pytest

from app.services import embeddings, retrieval, vector_store
from app.services.vector_store import SearchHit

HIT = SearchHit(
    0.9, "txt", "French defense", "C00", 21, 0, "e6", "https://ficgs.com/wikichess_21.html", "1. e4 e6", "fen"
)


class FauxEmbedder:
    def embed_queries(self, texts):
        self.textes = texts
        return [[1.0, 0.0, 0.0] for _ in texts]


class FauxStore:
    def __init__(self):
        self.appels = []

    def search(self, vector, limit=5, opening=None):
        self.appels.append(("search", vector, limit, opening))
        return [HIT]

    def find_by_fen(self, fen):
        self.appels.append(("fen", fen))
        return [HIT] if fen == "fen" else []

    def find_by_eco(self, eco, limit=20):
        self.appels.append(("eco", eco))
        return [HIT, HIT] if eco == "C00" else []


def test_search_passages_vectorise_la_question_puis_cherche(monkeypatch):
    emb, store = FauxEmbedder(), FauxStore()
    monkeypatch.setattr(embeddings, "get_embedder", lambda: emb)
    monkeypatch.setattr(vector_store, "get_vector_store", lambda: store)
    hits = retrieval.search_passages("  Défense française ? ", limit=3, opening="french")
    assert emb.textes == ["Défense française ?"]  # espaces superflus retirés
    assert store.appels == [("search", [1.0, 0.0, 0.0], 3, "french")]
    assert hits == [HIT]


def test_find_by_fen_sans_embedding(monkeypatch):
    store = FauxStore()
    monkeypatch.setattr(vector_store, "get_vector_store", lambda: store)
    monkeypatch.setattr(
        embeddings, "get_embedder", lambda: (_ for _ in ()).throw(AssertionError("pas d'embedding"))
    )
    assert retrieval.find_by_fen("fen") == [HIT]
    assert retrieval.find_by_fen("autre") == []


@pytest.fixture
def doubles(monkeypatch):
    emb, store = FauxEmbedder(), FauxStore()
    monkeypatch.setattr(embeddings, "get_embedder", lambda: emb)
    monkeypatch.setattr(vector_store, "get_vector_store", lambda: store)
    return emb, store


def test_context_palier_fen(doubles):
    _, store = doubles
    hits, mode = retrieval.context_for_position(
        "fen", {"eco": "C00", "name": "French"}, max_passages=2, min_score=0.8
    )
    assert (hits, mode) == ([HIT], "fen")
    assert store.appels == [("fen", "fen")]  # on s'arrête au premier palier qui répond


def test_context_palier_eco_deduplique_les_articles(doubles):
    _, store = doubles
    hits, mode = retrieval.context_for_position(
        "autre", {"eco": "C00", "name": "French"}, max_passages=2, min_score=0.8
    )
    assert (hits, mode) == ([HIT], "eco")  # deux chunks du même article → un seul passage
    assert [a[0] for a in store.appels] == ["fen", "eco"]


def test_context_palier_vectoriel_filtre_par_score_et_volume_eco(doubles):
    emb, store = doubles
    ouverture = {"eco": "C70", "name": "Ruy Lopez: Morphy Defense"}  # HIT est en C00 : même volume C
    hits, mode = retrieval.context_for_position("autre", ouverture, max_passages=2, min_score=0.8)
    assert (hits, mode) == ([HIT], "vectoriel") and emb.textes == ["Ruy Lopez: Morphy Defense"]
    hits, mode = retrieval.context_for_position("autre", ouverture, max_passages=2, min_score=0.95)
    assert (hits, mode) == ([], "aucun")  # score 0.9 < 0.95
    indienne = {"eco": "A45", "name": "Indian Defense"}
    hits, mode = retrieval.context_for_position("autre", indienne, max_passages=2, min_score=0.8)
    assert (hits, mode) == ([], "aucun")  # volume A ≠ C : un passage sans rapport n'est pas transmis
    hits, mode = retrieval.context_for_position(
        "autre", {"eco": "", "name": "Indian"}, max_passages=2, min_score=0.8
    )
    assert mode == "vectoriel"  # ECO inconnu : pas de filtre sur le volume


def test_context_sans_ouverture(doubles):
    emb, store = doubles
    assert retrieval.context_for_position("autre", None, max_passages=2, min_score=0.8) == ([], "aucun")
    assert not hasattr(emb, "textes")  # pas d'embedding sans nom d'ouverture
