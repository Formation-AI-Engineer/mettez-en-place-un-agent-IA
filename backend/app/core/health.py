"""Vérifications de connectivité vers les services d'infrastructure."""

import shutil

from pymilvus import MilvusClient
from pymongo import MongoClient

from app.core.config import get_settings


def check_mongo() -> str:
    settings = get_settings()
    try:
        client = MongoClient(settings.mongo_uri, serverSelectionTimeoutMS=2000)
        client.admin.command("ping")
        return "up"
    except Exception as exc:  # noqa: BLE001 - on veut remonter n'importe quelle panne
        return f"down: {type(exc).__name__}"


def check_milvus() -> str:
    settings = get_settings()
    try:
        client = MilvusClient(uri=settings.milvus_uri, timeout=2)
        client.list_collections()
        return "up"
    except Exception as exc:  # noqa: BLE001
        return f"down: {type(exc).__name__}"


def check_stockfish() -> str:
    settings = get_settings()
    return "up" if shutil.which(settings.stockfish_path) else "down: binaire introuvable"
