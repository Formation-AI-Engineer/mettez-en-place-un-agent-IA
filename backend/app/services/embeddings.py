"""Calcul des embeddings (vecteurs) avec sentence-transformers, sur CPU.

- Chargement **paresseux** : le modèle (≈ 470 Mo, 1 Go de RAM) n'est chargé qu'au premier appel,
  pas au démarrage de l'API, et une seule fois par processus (verrou).
- Préfixes `query:` / `passage:` : requis par la famille e5 (voir docs/BENCHMARK_EMBEDDINGS.md),
  vides pour d'autres modèles ; pilotés par la configuration.
- Vecteurs normalisés (norme 1) : la similarité cosinus devient un simple produit scalaire,
  ce que Milvus calcule avec la métrique "IP".
"""

import logging
import threading
import time
from functools import lru_cache

from app.core.config import get_settings

logger = logging.getLogger(__name__)
BATCH_SIZE = 16


class Embedder:
    def __init__(self, model_name: str, query_prefix: str = "", passage_prefix: str = "") -> None:
        self.model_name = model_name
        self.query_prefix = query_prefix
        self.passage_prefix = passage_prefix
        self._model = None
        self._lock = threading.Lock()

    @property
    def model(self):
        if self._model is None:
            with self._lock:
                if self._model is None:  # un autre thread a pu charger entre-temps
                    from sentence_transformers import SentenceTransformer  # import lourd (torch)

                    t = time.time()
                    self._model = SentenceTransformer(self.model_name, device="cpu")
                    logger.info("modèle d'embedding %s chargé en %.1f s", self.model_name, time.time() - t)
        return self._model

    @property
    def dimension(self) -> int:
        return int(self.model.get_sentence_embedding_dimension())

    def _encode(self, texts: list[str], prefix: str) -> list[list[float]]:
        if not texts:
            return []
        vectors = self.model.encode(
            [prefix + t for t in texts],
            batch_size=BATCH_SIZE,
            normalize_embeddings=True,
            show_progress_bar=False,
        )
        return [v.tolist() for v in vectors]

    def embed_queries(self, texts: list[str]) -> list[list[float]]:
        """Questions / requêtes de recherche."""
        return self._encode(texts, self.query_prefix)

    def embed_passages(self, texts: list[str]) -> list[list[float]]:
        """Chunks de documents à indexer."""
        return self._encode(texts, self.passage_prefix)


@lru_cache
def get_embedder() -> Embedder:

    s = get_settings()
    return Embedder(s.embedding_model, s.embedding_query_prefix, s.embedding_passage_prefix)
