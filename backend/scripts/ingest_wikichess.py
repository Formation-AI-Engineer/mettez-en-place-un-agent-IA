"""Ingestion des pages Wikichess enregistrées à la main : HTML → MongoDB (brut) → chunks → Milvus.

Usage (dans le conteneur backend) :
    python scripts/ingest_wikichess.py [--source data/raw/wikichess] [--reset] [--max-words 200]
"""

import argparse
import logging
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # /app

from app.core.logging import configure_logging  # noqa: E402
from app.core.mongo import get_database  # noqa: E402
from app.services.chunking import chunk_text  # noqa: E402
from app.services.embeddings import get_embedder  # noqa: E402
from app.services.vector_store import get_vector_store  # noqa: E402
from app.services.wikichess import WikichessArticle, parse_article, reconstruct_lines  # noqa: E402

logger = logging.getLogger("ingest")
MONGO_COLLECTION = "wikichess_articles"


def read_html(path: Path) -> str:
    """Le site sert de l'ISO-8859-1, mais un navigateur réenregistre la page en UTF-8."""
    data = path.read_bytes()
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        return data.decode("iso-8859-1")


def chunk_header(article: WikichessArticle, line: str) -> str:
    """En-tête ajouté à chaque chunk : le texte Wikichess ne nomme pas toujours l'ouverture ni les coups."""
    parts = [article.opening or "Chess opening"]
    if article.eco:
        parts.append(f"(ECO {article.eco})")
    parts.append(f"after {line}" if line else f"after ...{article.position_after}")
    return " ".join(parts) + "."


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", default="data/raw/wikichess", help="dossier des wikichess_*.html")
    parser.add_argument("--reset", action="store_true", help="recrée la collection Milvus avant d'insérer")
    parser.add_argument("--max-words", type=int, default=200)
    parser.add_argument("--overlap", type=int, default=30)
    args = parser.parse_args()
    configure_logging()

    files = sorted(Path(args.source).glob("*.html"))
    if not files:
        logger.error("aucun fichier .html dans %s (voir docs/INGESTION.md)", args.source)
        return 1
    logger.info("%d page(s) à ingérer", len(files))

    embedder, store, mongo = get_embedder(), get_vector_store(), get_database()[MONGO_COLLECTION]
    store.ensure_collection(reset=args.reset)

    # Première passe : analyse de toutes les pages, pour reconstituer les lignes (parent → enfant)
    articles: list[tuple[Path, WikichessArticle]] = []
    for path in files:
        article = parse_article(read_html(path))
        if not article.article_id:
            logger.warning("%s : identifiant d'article introuvable dans <title>, ignoré", path.name)
        elif not article.text:
            logger.warning("%s : pas de texte explicatif, ignoré", path.name)
        else:
            articles.append((path, article))
    lines = reconstruct_lines([a for _, a in articles])

    total_chunks = 0
    for path, article in articles:
        line = lines.get(article.article_id)
        header = chunk_header(article, line.san if line else "")
        chunks = chunk_text(article.text, max_words=args.max_words, overlap_words=args.overlap)
        t = time.time()
        texts = [f"{header}\n{c.text}" for c in chunks]
        vectors = embedder.embed_passages(texts)
        rows = [
            {
                "article_id": article.article_id,
                "chunk_index": c.index,
                "opening": article.opening or "",
                "eco": article.eco or "",
                "position_after": article.position_after,
                "line": line.san if line else "",
                "fen": line.fen if line else "",
                "source_url": article.source_url,
                "text": text,
                "vector": v,
            }
            for c, text, v in zip(chunks, texts, vectors, strict=True)
        ]
        store.delete_article(article.article_id)  # réingestion idempotente
        inserted = store.insert(rows)
        total_chunks += inserted

        mongo.replace_one(
            {"_id": article.article_id},
            {
                "_id": article.article_id,
                "opening": article.opening,
                "eco": article.eco,
                "position_after": article.position_after,
                "line": line.san if line else None,
                "fen": line.fen if line else None,
                "text": article.text,
                "contributors": article.contributors,
                "next_moves": [m.__dict__ for m in article.next_moves],
                "source_url": article.source_url,
                "file": path.name,
                "chunks": len(chunks),
                "ingested_at": datetime.now(UTC),
            },
            upsert=True,
        )
        logger.info(
            "%s : %s [%s] %s → %d chunk(s), %d mot(s), embeddings en %.1f s",
            path.name,
            article.title,
            article.eco,
            line.san if line else "(ligne inconnue)",
            inserted,
            len(article.text.split()),
            time.time() - t,
        )

    logger.info(
        "terminé : %d chunks dans Milvus (%s), %d articles dans MongoDB",
        total_chunks,
        store.collection,
        len(articles),
    )
    logger.info("total en base : %d chunks", store.count())
    return 0


if __name__ == "__main__":
    sys.exit(main())
