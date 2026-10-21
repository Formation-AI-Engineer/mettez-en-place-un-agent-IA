"""Collection Milvus des chunks Wikichess : schéma, insertion, recherche par similarité.

Schéma (une ligne = un chunk) :
  id (auto) | article_id | chunk_index | opening | eco | position_after | line | fen | source_url
  | text | vector
Métrique IP (produit scalaire) : les vecteurs sont normalisés par le service embeddings,
le score vaut donc la similarité cosinus (1 = identique).
"""

import logging
from dataclasses import dataclass
from functools import lru_cache
from typing import Any

from pymilvus import DataType, MilvusClient, MilvusException

from app.core.config import get_settings

logger = logging.getLogger(__name__)
TEXT_MAX_LENGTH = 4096
OUTPUT_FIELDS = [
    "article_id",
    "chunk_index",
    "opening",
    "eco",
    "position_after",
    "line",
    "fen",
    "source_url",
    "text",
]


class VectorStoreUnavailableError(RuntimeError):
    """Milvus injoignable ou collection absente : traduit en 503 par l'API."""


@dataclass(frozen=True)
class SearchHit:
    score: float
    text: str
    opening: str
    eco: str
    article_id: int
    chunk_index: int
    position_after: str
    source_url: str
    line: str = ""  # "1. e4 e5 2. Nf3 Nc6 3. Bc4" quand la chaîne de pages est complète
    fen: str = ""


class VectorStore:
    def __init__(self, uri: str, collection: str, dimension: int, timeout: float = 5.0) -> None:
        self.collection = collection
        self.dimension = dimension
        self._uri, self._timeout = uri, timeout
        self._client: MilvusClient | None = None

    @property
    def client(self) -> MilvusClient:
        """Connexion ouverte au premier usage : un Milvus arrêté ne doit pas empêcher l'API de démarrer."""
        if self._client is None:
            try:
                self._client = MilvusClient(uri=self._uri, timeout=self._timeout)
            except MilvusException as exc:
                raise VectorStoreUnavailableError(str(exc.message or exc)) from exc
        return self._client

    def ensure_collection(self, reset: bool = False) -> None:
        if reset and self.client.has_collection(self.collection):
            self.client.drop_collection(self.collection)
            logger.info("collection %s supprimée", self.collection)
        if self.client.has_collection(self.collection):
            return
        schema = self.client.create_schema(auto_id=True, enable_dynamic_field=False)
        schema.add_field("id", DataType.INT64, is_primary=True)
        schema.add_field("article_id", DataType.INT64)
        schema.add_field("chunk_index", DataType.INT64)
        schema.add_field("opening", DataType.VARCHAR, max_length=256)
        schema.add_field(
            "opening_lc", DataType.VARCHAR, max_length=256
        )  # pour le filtre (Milvus : like sensible à la casse)
        schema.add_field("eco", DataType.VARCHAR, max_length=8)
        schema.add_field("position_after", DataType.VARCHAR, max_length=256)
        schema.add_field("line", DataType.VARCHAR, max_length=256)
        schema.add_field("fen", DataType.VARCHAR, max_length=128)
        schema.add_field("source_url", DataType.VARCHAR, max_length=512)
        schema.add_field("text", DataType.VARCHAR, max_length=TEXT_MAX_LENGTH)
        schema.add_field("vector", DataType.FLOAT_VECTOR, dim=self.dimension)
        index = self.client.prepare_index_params()
        index.add_index(field_name="vector", index_type="AUTOINDEX", metric_type="IP")
        self.client.create_collection(self.collection, schema=schema, index_params=index)
        logger.info("collection %s créée (dim %d, métrique IP)", self.collection, self.dimension)

    def insert(self, rows: list[dict[str, Any]]) -> int:
        if not rows:
            return 0
        for r in rows:
            r.setdefault("opening_lc", r.get("opening", "").lower())
            r.setdefault("line", "")
            r.setdefault("fen", "")
        result = self.client.insert(self.collection, data=rows)
        self.client.flush(self.collection)
        return int(result["insert_count"])

    def delete_article(self, article_id: int) -> None:
        self.client.delete(self.collection, filter=f"article_id == {article_id}")

    def count(self) -> int:
        # get_collection_stats compte aussi les lignes supprimées non compactées : on compte réellement
        rows = self._guard(self.client.query, self.collection, filter="id >= 0", output_fields=["count(*)"])
        return int(rows[0]["count(*)"]) if rows else 0

    def search(self, vector: list[float], limit: int = 5, opening: str | None = None) -> list[SearchHit]:
        """Les `limit` chunks les plus proches ; `opening` restreint à une ouverture (sous-chaîne)."""
        kwargs: dict[str, Any] = {}
        if opening:
            kwargs["filter"] = f'opening_lc like "%{_safe(opening).lower()}%"'
        results = self._guard(
            self.client.search,
            self.collection,
            data=[vector],
            limit=limit,
            output_fields=OUTPUT_FIELDS,
            **kwargs,
        )
        return [
            SearchHit(score=round(float(hit["distance"]), 4), **{f: hit["entity"][f] for f in OUTPUT_FIELDS})
            for hit in results[0]
        ]

    def find_by_fen(self, fen: str) -> list[SearchHit]:
        """Les chunks de l'article décrivant exactement cette position (score 1 : correspondance exacte).

        Comparaison sur les 4 premiers champs de la FEN (pièces, trait, roques, en passant) : les compteurs
        de coups diffèrent quand la position est atteinte par un autre ordre de coups.
        """
        key = " ".join(_safe(fen).split()[:4])
        if not key:
            return []
        return self._query(f'fen like "{key} %"')

    def find_by_eco(self, eco: str, limit: int = 20) -> list[SearchHit]:
        """Les chunks des articles portant ce code ECO (score 1 : même famille d'ouverture)."""
        if not eco:
            return []
        return self._query(f'eco == "{_safe(eco)}"', limit=limit)

    def _query(self, flt: str, limit: int = 100) -> list[SearchHit]:
        rows = self._guard(
            self.client.query, self.collection, filter=flt, output_fields=OUTPUT_FIELDS, limit=limit
        )
        rows = sorted(rows, key=lambda r: (r["article_id"], r["chunk_index"]))
        return [SearchHit(score=1.0, **{f: r[f] for f in OUTPUT_FIELDS}) for r in rows]

    @staticmethod
    def _guard(fn, *args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except MilvusException as exc:
            raise VectorStoreUnavailableError(str(exc.message or exc)) from exc


def _safe(value: str) -> str:
    """Valeur insérée dans un filtre Milvus : on retire guillemets et antislashs."""
    return value.replace('"', "").replace("\\", "")


@lru_cache
def get_vector_store() -> VectorStore:
    from app.services.embeddings import get_embedder

    s = get_settings()
    return VectorStore(s.milvus_uri, s.milvus_collection, get_embedder().dimension)
