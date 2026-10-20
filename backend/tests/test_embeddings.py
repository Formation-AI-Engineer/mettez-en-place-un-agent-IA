import numpy as np
import pytest

from app.services.embeddings import Embedder, get_embedder


class FauxModele:
    """Imite SentenceTransformer : enregistre les textes reçus, renvoie des vecteurs non normalisés."""

    def __init__(self):
        self.recus: list[str] = []

    def get_sentence_embedding_dimension(self):
        return 3

    def encode(self, texts, batch_size, normalize_embeddings, show_progress_bar):
        self.recus.extend(texts)
        vecs = np.array([[3.0, 4.0, 0.0]] * len(texts))
        return vecs / np.linalg.norm(vecs, axis=1, keepdims=True) if normalize_embeddings else vecs


@pytest.fixture
def embedder():
    e = Embedder("faux/modele", query_prefix="query: ", passage_prefix="passage: ")
    e._model = FauxModele()  # injecté : aucun chargement réel
    return e


def test_prefixes_appliques(embedder):
    embedder.embed_queries(["quelle ouverture ?"])
    embedder.embed_passages(["La partie italienne...", "La sicilienne..."])
    assert embedder._model.recus == [
        "query: quelle ouverture ?",
        "passage: La partie italienne...",
        "passage: La sicilienne...",
    ]


def test_vecteurs_normalises_et_en_listes_python(embedder):
    [v] = embedder.embed_queries(["x"])
    assert isinstance(v, list) and len(v) == 3
    assert abs(sum(x * x for x in v) - 1.0) < 1e-6
    assert embedder.dimension == 3


def test_liste_vide_sans_appel_au_modele(embedder):
    assert embedder.embed_passages([]) == []
    assert embedder._model.recus == []


def test_chargement_paresseux():
    e = Embedder("faux/modele")
    assert e._model is None  # rien chargé à la construction


def test_get_embedder_lit_la_configuration():
    e = get_embedder()
    assert e.model_name and e.query_prefix == "query: " and e.passage_prefix == "passage: "


def test_modele_reel_e5_small():
    """Charge le vrai modèle (cache ./models) : dimension 384 et ordre des similarités cohérent."""
    e = get_embedder()
    if "e5-small" not in e.model_name:
        pytest.skip("test prévu pour multilingual-e5-small")
    assert e.dimension == 384
    [q] = e.embed_queries(["quelle est l'idée du fou en c4 dans l'italienne ?"])
    passages = e.embed_passages(
        [
            "L'ouverture italienne : les Blancs développent le fou en c4 pour attaquer f7.",
            "La défense sicilienne 1. e4 c5 est l'ouverture la plus jouée contre 1. e4.",
            "Pour préparer une tarte aux pommes, il faut une pâte brisée et des pommes.",
        ]
    )
    scores = [sum(a * b for a, b in zip(q, p, strict=True)) for p in passages]
    assert scores[0] > scores[1] > scores[2]
