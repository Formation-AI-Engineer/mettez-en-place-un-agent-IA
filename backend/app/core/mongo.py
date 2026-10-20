"""Connexion MongoDB partagée (un client par processus, pool de connexions interne)."""

from functools import lru_cache

from pymongo import MongoClient
from pymongo.database import Database

from app.core.config import get_settings


@lru_cache
def get_mongo_client() -> MongoClient:
    settings = get_settings()
    return MongoClient(settings.mongo_uri, serverSelectionTimeoutMS=2000)


def get_database() -> Database:
    return get_mongo_client()[get_settings().mongo_db]
