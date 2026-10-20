"""Cache des réponses d'API externes dans MongoDB.

Une collection par source (`lichess_cache`, `youtube_cache`...), un document par clé :
{"_id": clé, "value": réponse, "created_at": date}. Un index TTL supprime les documents
expirés automatiquement, côté serveur Mongo.

Le cache est un confort, pas une dépendance : si Mongo est injoignable, on consigne un
avertissement et on continue sans cache.
"""

import logging
from datetime import UTC, datetime
from typing import Any

from pymongo.errors import PyMongoError

from app.core.config import get_settings
from app.core.mongo import get_database

logger = logging.getLogger(__name__)
_indexed: set[str] = set()


def _collection(name: str):
    db = get_database()
    if name not in _indexed:
        db[name].create_index("created_at", expireAfterSeconds=get_settings().cache_ttl_seconds)
        _indexed.add(name)
    return db[name]


def get_cached(collection: str, key: str) -> Any | None:
    try:
        doc = _collection(collection).find_one({"_id": key})
    except PyMongoError as exc:
        logger.warning("cache %s indisponible en lecture : %s", collection, type(exc).__name__)
        return None
    return doc["value"] if doc else None


def set_cached(collection: str, key: str, value: Any) -> None:
    try:
        _collection(collection).replace_one(
            {"_id": key}, {"_id": key, "value": value, "created_at": datetime.now(UTC)}, upsert=True
        )
    except PyMongoError as exc:
        logger.warning("cache %s indisponible en écriture : %s", collection, type(exc).__name__)
