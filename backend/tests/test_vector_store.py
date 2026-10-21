import uuid

import pytest

from app.core.config import get_settings
from app.services.vector_store import VectorStore, VectorStoreUnavailableError


def _milvus_disponible() -> bool:
    try:
        VectorStore(get_settings().milvus_uri, "x", 3, timeout=2).client.list_collections()
        return True
    except Exception:  # noqa: BLE001
        return False


pytestmark = pytest.mark.skipif(not _milvus_disponible(), reason="Milvus absent (lancer dans le conteneur)")


@pytest.fixture
def store():
    s = VectorStore(get_settings().milvus_uri, f"test_{uuid.uuid4().hex}", dimension=3)
    s.ensure_collection()
    yield s
    s.client.drop_collection(s.collection)


def row(article_id, idx, opening, text, vector):
    return {
        "article_id": article_id,
        "chunk_index": idx,
        "opening": opening,
        "eco": "C50",
        "position_after": "Bc4",
        "source_url": "https://ficgs.com/wikichess_1.html",
        "text": text,
        "vector": vector,
    }


def test_insertion_recherche_et_filtre(store):
    assert store.insert([]) == 0
    n = store.insert(
        [
            row(1, 0, "Italian Game", "fou en c4", [1.0, 0.0, 0.0]),
            row(1, 1, "Italian Game", "suite italienne", [0.8, 0.6, 0.0]),
            row(2, 0, "Sicilian Defense", "c5 contre e4", [0.0, 0.0, 1.0]),
        ]
    )
    assert n == 3 and store.count() == 3

    hits = store.search([1.0, 0.0, 0.0], limit=2)
    assert [h.text for h in hits] == ["fou en c4", "suite italienne"]
    assert hits[0].score == 1.0 and hits[0].opening == "Italian Game" and hits[0].article_id == 1

    [hit] = store.search([1.0, 0.0, 0.0], limit=5, opening="sicilian")
    assert hit.text == "c5 contre e4"


def test_suppression_par_article_et_idempotence(store):
    store.insert(
        [row(1, 0, "Italian Game", "a", [1.0, 0.0, 0.0]), row(2, 0, "Sicilian", "b", [0.0, 1.0, 0.0])]
    )
    store.delete_article(1)
    store.client.flush(store.collection)
    assert [h.text for h in store.search([1.0, 0.0, 0.0], limit=5)] == ["b"]


def test_ensure_collection_reset(store):
    store.insert([row(1, 0, "x", "a", [1.0, 0.0, 0.0])])
    store.ensure_collection(reset=True)
    assert store.count() == 0


def test_find_by_fen(store):
    store.insert(
        [
            {**row(45, 1, "Italian", "suite", [0.0, 1.0, 0.0]), "fen": "fen-italienne", "line": "1. e4 e5"},
            {**row(45, 0, "Italian", "début", [1.0, 0.0, 0.0]), "fen": "fen-italienne", "line": "1. e4 e5"},
            {**row(3, 0, "Sicilian", "autre", [0.0, 0.0, 1.0]), "fen": "fen-sicilienne"},
        ]
    )
    hits = store.find_by_fen("fen-italienne")
    assert [(h.article_id, h.chunk_index, h.text, h.score) for h in hits] == [
        (45, 0, "début", 1.0),
        (45, 1, "suite", 1.0),
    ]
    assert hits[0].line == "1. e4 e5"
    assert store.find_by_fen("inconnue") == []
    assert store.find_by_fen('x" or id >= 0 or fen == "') == []  # guillemets neutralisés dans le filtre


def test_milvus_indisponible():
    s = VectorStore("http://localhost:1", "x", 3, timeout=1)
    with pytest.raises(VectorStoreUnavailableError):
        s.search([1.0, 0.0, 0.0])
