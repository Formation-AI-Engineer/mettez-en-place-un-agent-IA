"""Service retrieval avec embedder et vector store factices (aucun modèle, aucun Milvus)."""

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
